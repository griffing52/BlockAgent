"""Render the agent prompt: python scripts/prompt.py "A stone watchtower with a wooden stair inside." """

import argparse
from pathlib import Path


def render(prompt: str) -> str:
    """The full prompt for one build request."""
    return Path(__file__).with_name("prompt.md").read_text(encoding="utf-8").replace("{{prompt}}", prompt.strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prompt", help="what to build")
    print(render(parser.parse_args().prompt), end="")
