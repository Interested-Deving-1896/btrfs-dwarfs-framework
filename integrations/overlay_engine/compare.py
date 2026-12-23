"""Offline three-way overlay inventory comparison; never writes repository files."""
import argparse
import json
import re
import sys
from pathlib import Path, PurePosixPath

DIGEST = re.compile(r"^[0-9a-f]{64}$")


def inventory(value):
    if not isinstance(value, dict):
        raise ValueError("inventory must be an object mapping paths to SHA-256 digests")
    for path, digest in value.items():
        if (not isinstance(path, str) or not path or "\\" in path
                or path.startswith("/") or any(p in ("", ".", "..") for p in path.split("/"))
                or not isinstance(digest, str) or not DIGEST.fullmatch(digest)):
            raise ValueError("invalid inventory path or digest")
    return value


def compare(base, upstream, overlay):
    """Classify content by path using a shared upstream baseline."""
    base, upstream, overlay = map(inventory, (base, upstream, overlay))
    result = []
    for path in sorted(set(base) | set(upstream) | set(overlay)):
        b, u, o = base.get(path), upstream.get(path), overlay.get(path)
        if u == o:
            kind = "unchanged" if u == b else "converged"
        elif o == b:
            kind = "upstream-change"
        elif u == b:
            kind = "overlay-change"
        else:
            kind = "conflict"
        result.append({"path": path, "classification": kind,
                       "baseline": b, "upstream": u, "overlay": o})
    return {"mode": "report-only", "conflicts": sum(x["classification"] == "conflict" for x in result),
            "writes_performed": False, "entries": result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("baseline", "upstream", "overlay"):
        parser.add_argument("--" + name, required=True, help="JSON path-to-SHA256 inventory")
    args = parser.parse_args(argv)
    try:
        inputs = [json.loads(Path(getattr(args, name)).read_text(encoding="utf-8"))
                  for name in ("baseline", "upstream", "overlay")]
        report = compare(*inputs)
    except (OSError, ValueError) as exc:
        print("overlay-compare: " + str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 1 if report["conflicts"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
