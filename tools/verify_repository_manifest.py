#!/usr/bin/env python3
"""Read-only SHA-256 inventory check bound to the stage-zero Git index.

A passing result shows only that indexed bytes match the untrusted manifest.
It does NOT authenticate author, keys, source, human decisions, field data or ISO.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath

HEX = re.compile(r"[0-9a-f]{64}\Z")


def _no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def _tracked(root: Path):
    run = subprocess.run(["git", "-C", str(root), "ls-files", "--stage", "-z"],
                         check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         timeout=15)
    files = {}
    for item in run.stdout.split(b"\0"):
        if not item:
            continue
        header, raw_path = item.split(b"\t", 1)
        mode, blob, stage = header.decode("ascii").split(" ")
        path = raw_path.decode("utf-8", errors="strict")
        if path in files or stage != "0":
            raise ValueError("unmerged or duplicate Git index entry")
        if mode not in {"100644", "100755"}:
            raise ValueError("gitlink, symlink or unsupported Git mode")
        files[path] = blob
    return files


def _path_safe(path: object) -> bool:
    if not isinstance(path, str) or not path or path.startswith("/"):
        return False
    if "\\" in path or "\x00" in path or any(ord(c) < 32 for c in path):
        return False
    pure = PurePosixPath(path)
    return not any(part in {"", ".", ".."} for part in path.split("/")) and pure.as_posix() == path


def _object_format(root: Path) -> str:
    run = subprocess.run(["git", "-C", str(root), "rev-parse", "--show-object-format"],
                         check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         timeout=15)
    name = run.stdout.decode("ascii").strip()
    if name not in {"sha1", "sha256"}:
        raise ValueError("unsupported Git object format")
    return name


def _regular_path(root: Path, name: str) -> Path:
    target = root
    for part in PurePosixPath(name).parts:
        target = target / part
        if target.is_symlink():
            raise ValueError("unsafe filesystem entry")
    if not target.is_file() or not target.resolve().is_relative_to(root):
        raise ValueError("missing file or unsafe filesystem entry")
    return target


def _blob_hasher(object_format: str, size: int):
    digest = hashlib.new(object_format)
    digest.update(f"blob {size}\0".encode("ascii"))
    return digest


def verify(root: Path, manifest_name: str = "SHA256SUMS.json") -> dict:
    problems = []
    try:
        root = root.resolve(strict=True)
        if not _path_safe(manifest_name):
            raise ValueError("unsafe manifest name")
        tracked = _tracked(root)
        object_format = _object_format(root)
        if manifest_name not in tracked:
            raise ValueError("manifest is not indexed")
        manifest_bytes = _regular_path(root, manifest_name).read_bytes()
        manifest_blob = _blob_hasher(object_format, len(manifest_bytes))
        manifest_blob.update(manifest_bytes)
        if manifest_blob.hexdigest() != tracked[manifest_name]:
            raise ValueError("manifest bytes differ from Git index")
        manifest = json.loads(manifest_bytes.decode("utf-8"),
                              object_pairs_hook=_no_duplicate_keys)
        if not isinstance(manifest, dict) or manifest.get("self_excluded") is not True:
            raise ValueError("self-exclusion absent")
        if manifest.get("algorithm") != "SHA-256":
            raise ValueError("unexpected digest algorithm")
        records = manifest.get("files")
        if not isinstance(records, list) or not records:
            raise ValueError("empty or invalid manifest entries")
        paths, entries = set(), []
        for entry in records:
            if not isinstance(entry, dict):
                raise ValueError("non-object file entry")
            path, expected = entry.get("path"), entry.get("sha256")
            if not _path_safe(path) or path == manifest_name:
                raise ValueError("unsafe path or manifest self-hash")
            if path in paths:
                raise ValueError("duplicate path")
            if not isinstance(expected, str) or HEX.fullmatch(expected) is None:
                raise ValueError("noncanonical SHA-256")
            paths.add(path)
            entries.append((path, expected))
        if manifest.get("file_count") != len(entries):
            raise ValueError("file count mismatch")
        if set(tracked) != paths | {manifest_name}:
            raise ValueError("Git tracked tree differs from inventory")
        aggregate = hashlib.sha256()
        for path, expected in sorted(entries):
            target = _regular_path(root, path)
            digest = hashlib.sha256()
            with target.open("rb") as stream:
                size = os.fstat(stream.fileno()).st_size
                blob = _blob_hasher(object_format, size)
                total = 0
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
                    blob.update(chunk)
                    total += len(chunk)
            if total != size or blob.hexdigest() != tracked[path]:
                raise ValueError("file bytes differ from Git index: " + path)
            if digest.hexdigest() != expected:
                raise ValueError("file hash mismatch: " + path)
            aggregate.update(f"{path}\0{expected}\n".encode("utf-8"))
        if manifest.get("global_sha256") != aggregate.hexdigest():
            raise ValueError("global aggregate hash mismatch")
        return {"status": "LOCAL_INTEGRITY_ONLY", "files_checked": len(entries),
                "global_sha256": aggregate.hexdigest(), "promotion": "BLOCKED",
                "limitations": ["manifest_is_not_signed", "not_external_validation",
                                "not_field_truth", "not_human_approval"], "findings": []}
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError, json.JSONDecodeError) as exc:
        problems.append(str(exc))
        return {"status": "BLOCKED", "files_checked": 0, "promotion": "BLOCKED",
                "findings": problems}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=".", type=Path)
    parser.add_argument("--manifest", default="SHA256SUMS.json")
    args = parser.parse_args()
    report = verify(args.root, args.manifest)
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "LOCAL_INTEGRITY_ONLY" else 1


if __name__ == "__main__":
    raise SystemExit(main())
