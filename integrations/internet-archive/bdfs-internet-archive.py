#!/usr/bin/env python3
"""Read-only Internet Archive discovery client for BDFS.

This adapter intentionally performs HTTP GET requests only. It does not
authenticate, upload, alter metadata, delete, or download archive payloads.
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

API_BASE = "https://archive.org"
USER_AGENT = "BDFS-Internet-Archive-Integration/0.1 (+https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework)"
DEFAULT_TIMEOUT = 20
MAX_TIMEOUT = 120
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
SEARCH_FIELDS = ("identifier", "title", "mediatype", "year", "creator")
FILE_FIELDS = ("name", "size", "format", "md5", "sha1", "source", "mtime")


class ArchiveError(RuntimeError):
    """Raised when the Archive.org API cannot provide a valid response."""


def _get_json(url: str, timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    if not 1 <= timeout <= MAX_TIMEOUT:
        raise ValueError(f"timeout must be between 1 and {MAX_TIMEOUT} seconds")
    request = Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        method="GET",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            content_length = response.headers.get("Content-Length")
            if content_length:
                try:
                    if int(content_length) > MAX_RESPONSE_BYTES:
                        raise ArchiveError(
                            f"Archive.org response exceeds {MAX_RESPONSE_BYTES} byte limit"
                        )
                except ValueError:
                    pass
            raw_payload = response.read(MAX_RESPONSE_BYTES + 1)
            if len(raw_payload) > MAX_RESPONSE_BYTES:
                raise ArchiveError(
                    f"Archive.org response exceeds {MAX_RESPONSE_BYTES} byte limit"
                )
            payload = json.loads(raw_payload.decode("utf-8"))
    except ArchiveError:
        raise
    except (HTTPError, URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArchiveError(f"Archive.org request failed: {exc}") from exc
    if not isinstance(payload, dict):
        raise ArchiveError("Archive.org returned a non-object JSON response")
    return payload


def get_metadata(identifier: str, timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Return the public metadata record for one exact Archive.org identifier."""
    if not identifier or not identifier.strip():
        raise ValueError("identifier must not be empty")
    url = f"{API_BASE}/metadata/{quote(identifier.strip(), safe='')}"
    return _get_json(url, timeout=timeout)


def search_items(
    query: str, rows: int = 50, page: int = 1, timeout: int = DEFAULT_TIMEOUT
) -> dict[str, Any]:
    """Search public Archive.org item metadata using Advanced Search."""
    if not query or not query.strip():
        raise ValueError("query must not be empty")
    if not 1 <= rows <= 100:
        raise ValueError("rows must be between 1 and 100")
    if page < 1:
        raise ValueError("page must be at least 1")
    params: list[tuple[str, str]] = [
        ("q", query.strip()),
        ("output", "json"),
        ("rows", str(rows)),
        ("page", str(page)),
    ]
    params.extend(("fl[]", field) for field in SEARCH_FIELDS)
    return _get_json(f"{API_BASE}/advancedsearch.php?{urlencode(params)}", timeout=timeout)


def list_files(identifier: str, timeout: int = DEFAULT_TIMEOUT) -> dict[str, Any]:
    """Return a bounded file catalogue (not file contents or download links)."""
    metadata = get_metadata(identifier, timeout=timeout)
    files = metadata.get("files", [])
    if not isinstance(files, list):
        raise ArchiveError("Archive.org metadata has an invalid files collection")
    selected = [
        {key: entry[key] for key in FILE_FIELDS if key in entry}
        for entry in files if isinstance(entry, dict)
    ]
    return {"identifier": identifier, "files": selected, "count": len(selected)}


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only Archive.org discovery for BDFS (GET-only; no uploads or mutations)."
    )
    parser.add_argument(
        "--timeout", type=int, default=DEFAULT_TIMEOUT,
        help=f"HTTP timeout in seconds (1-{MAX_TIMEOUT}; default: {DEFAULT_TIMEOUT})",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    metadata = subparsers.add_parser("metadata", help="fetch public item metadata")
    metadata.add_argument("identifier")
    search = subparsers.add_parser("search", help="search public item metadata")
    search.add_argument("query")
    search.add_argument("--rows", type=int, default=50)
    search.add_argument("--page", type=int, default=1)
    files = subparsers.add_parser("files", help="list public item file metadata")
    files.add_argument("identifier")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if not 1 <= args.timeout <= MAX_TIMEOUT:
        print(f"error: timeout must be between 1 and {MAX_TIMEOUT} seconds", file=sys.stderr)
        return 2
    try:
        if args.command == "metadata":
            result = get_metadata(args.identifier, timeout=args.timeout)
        elif args.command == "search":
            result = search_items(args.query, args.rows, args.page, timeout=args.timeout)
        else:
            result = list_files(args.identifier, timeout=args.timeout)
    except (ArchiveError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    json.dump(result, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
