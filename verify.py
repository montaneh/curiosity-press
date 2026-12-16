"""Offline reproduction. Compare two fresh builds per fixture with committed digests."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent


def run(*args):
    call = [sys.executable, "-B", "-m", "curiosity", *args]
    job = subprocess.run(call, cwd=ROOT, text=True, capture_output=True)
    if job.returncode:
        raise SystemExit(job.stderr)
    return json.loads(job.stdout)


def verify():
    with TemporaryDirectory() as temp:
        cases = json.loads((ROOT / "tests/golden.json").read_text(encoding="utf-8"))
        for name, expected in cases.items():
            builds = []
            for n in (1, 2):
                dest = Path(temp) / f"{name}-{n}"
                args = ["--config", f"examples/{name}.json", "--output", str(dest)]
                for action in ("build", "check"):
                    result = run(action, *args)
                    if result.pop("action") != action or result != expected:
                        raise SystemExit(f"{name} {action}: expected {expected!r}, received {result!r}")
                builds.append({p.relative_to(dest): p.read_bytes()
                               for p in dest.rglob("*") if p.is_file()})
            if builds[0] != builds[1]:
                raise SystemExit(f"{name}: non-reproducible output")
            print(f"{name} PASS 2 builds + 2 checks", json.dumps(expected, sort_keys=True))


if __name__ == "__main__":
    verify()
