"""Validate a submission: python scripts/verify.py WORKSPACE

WORKSPACE holds the agent's build.py. build() is rebuilt from the source and checked; the rebuilt grid is written to
WORKSPACE/verified.npz, and whether it matches the delivered build.npz is recorded, not judged. Writes
WORKSPACE/verification.json and exits nonzero for an invalid submission.

build.py is code written by a model. Run this inside the container with the network off:

    docker run --rm --network none -v "$PWD/work:/work" blockagent python /opt/blockagent/scripts/verify.py /work
"""

import argparse
from contextlib import redirect_stdout
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

MAX_SIDE, MIN_BLOCKS = 32, 100


def rebuild(work: Path):
    sys.path.insert(0, str(work))
    spec = importlib.util.spec_from_file_location("build", work / "build.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build()


def verify(work: Path) -> dict:
    import numpy as np

    import blockagent as ba

    started, errors, report = time.perf_counter(), [], {"blockagent": ba.__version__}
    try:
        report["build_sha256"] = hashlib.sha256((work / "build.py").read_bytes()).hexdigest()
        os.chdir(work)
        with redirect_stdout(sys.stderr):  # keep stdout for the report
            build = rebuild(work)
        if not isinstance(build, ba.Build):
            raise TypeError(f"build() returned {type(build).__name__}, not a blockagent.Build")
        if max(build.size) > MAX_SIDE:
            errors.append(f"grid {build.size} is larger than {MAX_SIDE} on a side")
        if build.count() < MIN_BLOCKS:
            errors.append(f"{build.count()} blocks, fewer than {MIN_BLOCKS}")
        result = ba.check(build)
        errors += [str(f) for f in result.errors]
        report.update(stats=result.stats, warnings=[str(f) for f in result.warnings],
                      findings=[f.as_dict() for f in result.findings], blocks_by_name=dict(build.blocks()))
        build.write(work / "verified.npz")
        delivered = work / "build.npz"
        if delivered.exists():
            other = ba.Build.load(delivered)
            same = other.size == build.size and bool(
                (np.array(other.palette, object)[other.grid] == np.array(build.palette, object)[build.grid]).all())
            report["npz_reproduced"] = same
        else:
            report["npz_reproduced"] = None
    except Exception as exc:  # noqa: BLE001
        errors.append(f"{type(exc).__name__}: {exc}")
    return dict(report, valid=not errors, errors=errors, seconds=round(time.perf_counter() - started, 3))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("-o", "--output", type=Path, help="report path (default: WORKSPACE/verification.json)")
    args = parser.parse_args()
    work = args.workspace.resolve()
    output = (args.output or work / "verification.json").resolve()
    report = verify(work)
    text = json.dumps(report, indent=2) + "\n"
    output.write_text(text)
    print(text, end="")
    return int(not report["valid"])


if __name__ == "__main__":
    raise SystemExit(main())
