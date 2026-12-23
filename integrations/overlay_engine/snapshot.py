"""Build a deterministic content inventory of an already materialized snapshot."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys


def snapshot(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("snapshot root must be a real directory")
    result = {}
    def visit(directory):
        for entry in sorted(directory.iterdir()):
            if entry.name == ".git":
                continue
            if entry.is_symlink():
                raise ValueError("symlinks require explicit handling: " + str(entry))
            if entry.is_dir():
                visit(entry)
            elif entry.is_file():
                digest = hashlib.sha256()
                with entry.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        digest.update(chunk)
                result[entry.relative_to(root).as_posix()] = digest.hexdigest()
            else:
                raise ValueError("unsupported file type: " + str(entry))
    visit(root)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(snapshot(args.directory), indent=2, sort_keys=True))
    except (OSError, ValueError) as exc:
        print("overlay-snapshot: " + str(exc), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
