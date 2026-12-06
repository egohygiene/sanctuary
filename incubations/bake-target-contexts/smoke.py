#!/usr/bin/env python3
"""Check the synthetic Bake graph and inherited downstream filesystem."""

import argparse
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
EXPECTED_FILES = {
    "base-marker.txt": b"sanctuary-base-context-v1\n",
    "consumer-marker.txt": b"sanctuary-downstream-context-v1\n",
}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--file", type=Path, default=HERE / "docker-bake.hcl")
    parser.add_argument(
        "--print-only", action="store_true",
        help="Check the resolved graph without building.",
    )
    args = parser.parse_args()
    command = ["docker", "buildx", "bake", "--file", str(args.file.resolve())]
    graph = json.loads(subprocess.check_output(
        command + ["--print", "consumer"], cwd=HERE, text=True,
    ))
    targets = graph["target"]
    base = targets.get("base", {})
    consumer = targets.get("consumer", {})
    if consumer.get("contexts", {}).get("base") != "target:base":
        parser.exit(1, "FAIL: consumer must bind base to target:base before building.\n")
    platforms = consumer.get("platforms", [])
    if len(platforms) != 1 or base.get("platforms") != platforms:
        parser.exit(1, "FAIL: this smoke test requires one matching base/consumer platform.\n")
    if args.print_only:
        print(json.dumps({
            "graph": "pass", "platform": platforms[0], "build": "not-run",
        }))
        return
    with tempfile.TemporaryDirectory(prefix="sanctuary-bake-smoke-") as output:
        subprocess.run(
            command + ["--set", f"consumer.output=type=local,dest={output}",
                       "--progress=plain", "consumer"],
            cwd=HERE, check=True,
        )
        files = {
            str(path.relative_to(output)): path.read_bytes()
            for path in Path(output).rglob("*") if path.is_file()
        }
        if files != EXPECTED_FILES:
            parser.exit(1, "FAIL: downstream export did not preserve the exact base and consumer markers.\n")
    print(json.dumps({"graph": "pass", "platform": platforms[0], "downstream_filesystem": "pass"}))


if __name__ == "__main__":
    main()
