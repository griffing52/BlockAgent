"""Run a coding agent on build tasks, one container per task, and verify what it delivers.

    docker build -t blockagent .
    docker build -t blockagent-codex -f Dockerfile.codex .      # Codex CLI, OpenAI API
    docker build -t blockagent-qwen -f Dockerfile.qwen .        # Qwen Code, any OpenAI-compatible server

    python scripts/run_agent.py --agent codex --model gpt-6.1-sol --effort high --budget-usd 5 \\
        --tasks benchmark/example/tasks.json --out runs/codex_example
    python scripts/run_agent.py --agent qwen --model qwen4 --base-url http://127.0.0.1:11434/v1 \\
        --tasks benchmark/example/tasks.json --out runs/qwen_example

Each task gets an empty workspace mounted at /work, the prompt from scripts/prompt.py on stdin, and one agent
session. The delivered build.py is then rebuilt and checked by scripts/verify.py in a second container with the
network off.

Local models. ``--agent qwen`` talks to ``--base-url``. When that is a loopback address (Ollama's default), the
runner relays one port on the Docker bridge to it, so the container reaches the model server and nothing else on
the host's loopback. Give the model enough context for the toolkit source plus the session and its own
reasoning, 128k tokens if it fits; with Ollama that means a model variant with ``PARAMETER num_ctx 131072``. Pass
the same number as ``--context`` so the CLI compacts history before the server cuts it off. A local run costs nothing and needs no
budget.

Spending. ``--agent codex`` calls a paid API. Cost is known only when a session ends, so the budget is enforced
between tasks: a task starts only while ``spent + --reserve-usd <= --budget-usd``, and the run stops if a session
reports no usage. ``--max-turns`` bounds one session. Prices are per million tokens (input, cached input, output);
check them before a launch and pass ``--price`` if the table below is out of date. For a paid endpoint behind
``--agent qwen``, pass ``--price`` and ``--budget-usd`` and the same rule applies.

Keys. The OpenAI key is read from OPENAI_API_KEY, or from that line of ``--env-file``. It is passed to the
container by name, used for a login inside the container that disappears with it, and never printed or written to
the run folder. ``--agent qwen`` reads its key from the variable named by ``--key-env``; without that flag it sends a
placeholder, which is what a local server expects.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).parent))
from prompt import render  # noqa: E402

#: USD per 1M tokens (input, cached input, output), OpenAI standard tier, read 2026-12-04.
PRICES = {"gpt-6-astra": (10.00, 1.00, 50.00), "gpt-6.1-sol": (2.00, 0.10, 10.00), "gpt-6-sol": (2.00, 0.20, 10.00),
          "gpt-6-luna": (0.10, 0.01, 0.50), "gpt-5.6-sol": (5.00, 0.50, 30.00), "gpt-5.6-luna": (0.20, 0.02, 1.20)}
TOOL_ITEMS = ("command_execution", "file_change", "mcp_tool_call", "web_search")
DELIVERABLES = ("build.py", "build.npz")


def api_key(env_file: Path | None, var: str = "OPENAI_API_KEY") -> str | None:
    if os.environ.get(var):
        return os.environ[var]
    if env_file and env_file.exists():
        for line in env_file.read_text().splitlines():
            name, _, value = line.partition("=")
            if name.strip().removeprefix("export ").strip() == var:
                return value.strip().strip("'\"")
    return None


def _pump(src: socket.socket, dst: socket.socket) -> None:
    try:
        while data := src.recv(65536):
            dst.sendall(data)
    except OSError:
        pass
    finally:
        for s in (src, dst):
            try:
                s.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass


def forward(upstream: str) -> str:
    """Expose one host port to containers and return its URL.

    A local model server usually listens on 127.0.0.1, which a container cannot reach. Rather than give the agent
    the host's whole network, this listens on the Docker bridge address and relays to ``upstream`` only.
    """
    u = urlparse(upstream)
    gateway = subprocess.run(["docker", "network", "inspect", "bridge", "-f", "{{(index .IPAM.Config 0).Gateway}}"],
                             capture_output=True, text=True, check=True).stdout.strip()
    srv = socket.create_server((gateway, 0))

    def serve() -> None:
        while True:
            client, _ = srv.accept()
            try:
                up = socket.create_connection((u.hostname, u.port or 80))
            except OSError:
                client.close()
                continue
            for a, b in ((client, up), (up, client)):
                threading.Thread(target=_pump, args=(a, b), daemon=True).start()

    threading.Thread(target=serve, daemon=True).start()
    return f"http://{gateway}:{srv.getsockname()[1]}"


def codex(ws: Path, prompt: str, a, key: str) -> dict:
    """One Codex session in the container; returns usage, turn count and cost."""
    flags = ["exec", "--json", "--skip-git-repo-check", "--dangerously-bypass-approvals-and-sandbox", "--ephemeral",
             "-c", "web_search=disabled", "-m", a.model, "-c", f"model_reasoning_effort={a.effort}"]
    cmd = ["docker", "run", "--rm", "-i", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "OPENAI_API_KEY",
           "-e", "HOME=/tmp", "-v", f"{ws}:/work", "-w", "/work", a.image,
           # Codex does not read the key from the environment for `exec`; log in inside the container first.
           "sh", "-c", 'printenv OPENAI_API_KEY | codex login --with-api-key >/dev/null 2>&1 && exec codex "$@"',
           "sh", *flags, "-"]
    started, usage, tools, killed = time.time(), {}, 0, False
    with open(ws / "agent_events.jsonl", "w") as log:
        p = subprocess.Popen(cmd, cwd=ws, env={**os.environ, "OPENAI_API_KEY": key}, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
        p.stdin.write(prompt)
        p.stdin.close()
        for line in p.stdout:
            log.write(line)
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "turn.completed":
                for k, v in (ev.get("usage") or {}).items():
                    if isinstance(v, (int, float)):
                        usage[k] = usage.get(k, 0) + v
            if ev.get("type") == "item.completed" and (ev.get("item") or {}).get("type") in TOOL_ITEMS:
                tools += 1
                if tools >= a.max_turns or time.time() - started > a.timeout:
                    killed = True
                    os.killpg(p.pid, signal.SIGTERM)
                    break
        rc = p.wait()
    return record(a, usage, usage.get("cached_input_tokens", 0), rc, killed, tools, started)


def record(a, usage: dict, cached: int, rc: int, killed: bool, tools: int, started: float) -> dict:
    price = tuple(a.price) if a.price else PRICES.get(a.model)
    # No usage event (a session killed at the cap, or a crash) means unknown cost, not zero.
    cost = 0.0 if price and not any(price) else None if price is None or not usage.get("input_tokens") else round(
        ((usage["input_tokens"] - cached) * price[0] + cached * price[1] + usage.get("output_tokens", 0) * price[2])
        / 1e6, 4)
    return {"agent": a.agent, "model": a.model, "effort": a.effort, "exit_code": rc, "killed_at_cap": killed,
            "turns": tools, "input_tokens": usage.get("input_tokens", 0), "cached_input_tokens": cached,
            "output_tokens": usage.get("output_tokens", 0), "cost_usd": cost, "price_per_mtok": price,
            "wall_s": round(time.time() - started, 1)}


def qwen(ws: Path, prompt: str, a, key: str) -> dict:
    """One Qwen Code session in the container against an OpenAI-compatible server."""
    flags = ["-y", "-o", "stream-json", "--auth-type", "openai", "--openai-base-url", a.container_url, "-m", a.model,
             "--exclude-tools", "web_fetch", "--max-tool-calls", str(a.max_turns), "--max-wall-time", f"{a.timeout}s"]
    cmd = ["docker", "run", "--rm", "-i", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "OPENAI_API_KEY",
           "-e", "HOME=/tmp", "-e", "QWEN_CODE_SUPPRESS_YOLO_WARNING=1", "-v", f"{ws}:/work", "-w", "/work",
           "-e", "QWEN_SETTINGS", a.image,
           # Settings are per session: the container's HOME starts empty.
           "sh", "-c", 'mkdir -p /tmp/.qwen && printenv QWEN_SETTINGS > /tmp/.qwen/settings.json && exec qwen "$@"',
           "sh", *flags]
    gen = {"timeout": a.request_timeout * 1000, "modalities": {"image": True}}
    if a.context:
        gen["contextWindowSize"] = a.context      # lets the CLI compact history before the server truncates it
    settings = {"model": {"generationConfig": gen, **({"reasoningEffort": a.effort} if a.effort else {})}}
    started, total, summed, tools, killed = time.time(), None, {}, 0, False
    with open(ws / "agent_events.jsonl", "w") as log:
        p = subprocess.Popen(cmd, cwd=ws, env={**os.environ, "OPENAI_API_KEY": key, "QWEN_SETTINGS": json.dumps(settings)}, stdin=subprocess.PIPE,
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
        p.stdin.write(prompt)
        p.stdin.close()
        for line in p.stdout:
            log.write(line)
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") == "result":
                total = ev.get("usage") or {}
            if ev.get("type") == "assistant":
                msg = ev.get("message") or {}
                for k, v in (msg.get("usage") or {}).items():
                    if isinstance(v, (int, float)):
                        summed[k] = summed.get(k, 0) + v
                tools += sum(c.get("type") == "tool_use" for c in msg.get("content") or [])
                # The CLI enforces both caps itself; this is the backstop if it does not exit.
                if tools > a.max_turns + 5 or time.time() - started > a.timeout + 120:
                    killed = True
                    os.killpg(p.pid, signal.SIGTERM)
                    break
        rc = p.wait()
    usage = total or summed
    return record(a, usage, usage.get("cache_read_input_tokens", 0), rc, killed or rc == 55, tools, started)


def verify(ws: Path, a) -> dict:
    """scripts/verify.py in a container with no network: build.py is model-written code."""
    if not (ws / "build.py").exists():
        return {"valid": False, "errors": ["the agent left no build.py"]}
    cmd = ["docker", "run", "--rm", "--network", "none", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "HOME=/tmp",
           "-v", f"{ws}:/work", "-w", "/work", a.verify_image, "python", "/opt/blockagent/scripts/verify.py", "/work"]
    try:
        subprocess.run(cmd, capture_output=True, text=True, timeout=a.verify_timeout)
        return json.loads((ws / "verification.json").read_text())
    except (subprocess.TimeoutExpired, OSError, json.JSONDecodeError) as exc:
        return {"valid": False, "errors": [f"verify failed: {type(exc).__name__}: {exc}"]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tasks", type=Path, required=True, help='JSON list of {"id", "prompt"}')
    ap.add_argument("--only", nargs="*", help="task ids to run (default: all)")
    ap.add_argument("--limit", type=int, help="stop after this many tasks in this invocation")
    ap.add_argument("--resume", action="store_true",
                    help="keep the tasks --out already has and run the rest; the budget covers this invocation only")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--agent", choices=("codex", "qwen"), default="codex")
    ap.add_argument("--model", default="gpt-6.1-sol")
    ap.add_argument("--effort", help="reasoning effort (default: high for codex, the model's own for qwen)")
    ap.add_argument("--context", type=int, help="the model's context window in tokens (qwen only)")
    ap.add_argument("--request-timeout", type=int, default=900, help="seconds one model request may take (qwen only)")
    ap.add_argument("--image", help="agent image (default: blockagent-<agent>)")
    ap.add_argument("--base-url", default="http://127.0.0.1:11434/v1", help="OpenAI-compatible server (qwen only)")
    ap.add_argument("--key-env", help="variable holding the server's key (qwen only; a local server needs none)")
    ap.add_argument("--verify-image", default="blockagent")
    ap.add_argument("--max-turns", type=int, default=120, help="tool calls after which a session is stopped")
    ap.add_argument("--timeout", type=int, default=3600, help="seconds after which a session is stopped")
    ap.add_argument("--verify-timeout", type=int, default=300)
    ap.add_argument("--budget-usd", type=float, help="required unless the model is local")
    ap.add_argument("--reserve-usd", type=float, default=2.0, help="what one more task may cost")
    ap.add_argument("--price", type=float, nargs=3, metavar=("IN", "CACHED", "OUT"))
    ap.add_argument("--env-file", type=Path, help="file with an OPENAI_API_KEY=... line")
    a = ap.parse_args()
    a.image = a.image or f"blockagent-{a.agent}"
    if a.agent == "codex":
        a.effort = a.effort or "high"
        key = api_key(a.env_file)
        if not key:
            sys.exit("OPENAI_API_KEY is not set and --env-file has no such line")
        if not a.price and a.model not in PRICES:
            sys.exit(f"no price known for {a.model}; pass --price so spending can be tracked")
    else:
        local = urlparse(a.base_url).hostname in ("127.0.0.1", "localhost", "::1")
        key = (api_key(a.env_file, a.key_env) if a.key_env else None) or "local"
        if not a.price:
            if not local:
                sys.exit(f"{a.base_url} is not local; pass --price and --budget-usd so spending can be tracked")
            a.price = [0.0, 0.0, 0.0]
        a.container_url = forward(a.base_url) + urlparse(a.base_url).path if local else a.base_url
    if a.budget_usd is None:
        if any(a.price or PRICES[a.model]):
            sys.exit("--budget-usd is required for a paid model")
        a.budget_usd, a.reserve_usd = 0.0, 0.0
    tasks = [t for t in json.loads(a.tasks.read_text()) if not a.only or t["id"] in a.only]
    run = a.out.resolve()
    (run / "tasks").mkdir(parents=True, exist_ok=True)
    (run / "prompts").mkdir(exist_ok=True)
    cfg = {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()
           if k not in ("env_file", "container_url")}
    (run / "config.json").write_text(json.dumps({**cfg, "task_ids": [t["id"] for t in tasks]}, indent=2))
    records, spent, stopped, ran = [], 0.0, None, 0
    if a.resume and (run / "records.jsonl").exists():
        records = [json.loads(l) for l in (run / "records.jsonl").read_text().splitlines() if l.strip()]
    done = {r["task"] for r in records}
    with open(run / "records.jsonl", "a" if a.resume else "w") as fh:
        for t in tasks:
            if t["id"] in done:
                continue
            if a.limit is not None and ran >= a.limit:
                stopped = f"limit: {a.limit} tasks in this invocation"
                break
            ran += 1
            if spent + a.reserve_usd > a.budget_usd:
                stopped = f"budget: spent ${spent:.2f}, reserve ${a.reserve_usd:.2f}, budget ${a.budget_usd:.2f}"
                print(f"stopping before {t['id']}: {stopped}", flush=True)
                break
            ws = run / "tasks" / t["id"]
            if ws.exists():
                shutil.rmtree(ws)
            ws.mkdir(parents=True)
            prompt = render(t["prompt"])
            (run / "prompts" / f"{t['id']}.txt").write_text(prompt)
            use = (codex if a.agent == "codex" else qwen)(ws, prompt, a, key)
            rep = verify(ws, a)
            rec = {"task": t["id"], "prompt": t["prompt"], "valid": bool(rep.get("valid")),
                   "errors": rep.get("errors"), "warnings": rep.get("warnings"), "stats": rep.get("stats"),
                   "delivered": [f for f in DELIVERABLES if (ws / f).exists()], "usage": use}
            records.append(rec)
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(f"{t['id']}: valid={rec['valid']} blocks={(rec['stats'] or {}).get('blocks')} turns={use['turns']} "
                  f"cost={use['cost_usd']} wall={use['wall_s']}s {(rec['errors'] or [''])[0][:120]}", flush=True)
            if use["cost_usd"] is None:
                stopped = f"{t['id']} reported no usage, so spending can no longer be tracked"
                print(f"stopping: {stopped}", flush=True)
                break
            spent += use["cost_usd"]
    n = len(records)
    total = sum(r["usage"]["cost_usd"] or 0.0 for r in records)
    summary = {"n": n, "valid": sum(r["valid"] for r in records), "spent_usd": round(total, 4),
               "spent_this_invocation_usd": round(spent, 4),
               "mean_turns": round(sum(r["usage"]["turns"] for r in records) / n, 1) if n else None,
               "mean_wall_s": round(sum(r["usage"]["wall_s"] for r in records) / n, 1) if n else None,
               "input_tokens": sum(r["usage"]["input_tokens"] for r in records),
               "cached_input_tokens": sum(r["usage"]["cached_input_tokens"] for r in records),
               "output_tokens": sum(r["usage"]["output_tokens"] for r in records),
               "stopped_early": stopped,
               "tasks_not_run": [t["id"] for t in tasks if t["id"] not in {r["task"] for r in records}]}
    (run / "summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
