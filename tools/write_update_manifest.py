"""Generate the static release feed after checking the exported archive hash."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from calendar_workflow.generate import APP_VERSION
from calendar_workflow.update_service import UpdateError, _parse_checksum, create_update_manifest, parse_update_manifest


def write_update_manifest(archive: Path, output: Path, notes: str) -> dict:
    expected = f"CalendarWorkflow-{APP_VERSION}-windows-x64.zip"
    if archive.name != expected:
        raise UpdateError("归档文件名与当前应用版本不一致。")
    checksum = _parse_checksum(Path(str(archive) + ".sha256").read_bytes(), expected)
    digest = hashlib.sha256()
    with archive.open("rb") as source:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
    if digest.hexdigest() != checksum:
        raise UpdateError("归档 SHA-256 不匹配，拒绝生成更新清单。")
    manifest = create_update_manifest(APP_VERSION, checksum, notes)
    parse_update_manifest(manifest, "0.0.0")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8", newline="\n") as destination:
        json.dump(manifest, destination, ensure_ascii=False, indent=2)
        destination.write("\n")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--notes", type=Path, required=True)
    args = parser.parse_args()
    try:
        manifest = write_update_manifest(args.archive, args.output, args.notes.read_text(encoding="utf-8"))
    except (OSError, ValueError, UpdateError) as exc:
        parser.exit(1, f"Update manifest failed: {exc}\n")
    print(f"Static update manifest: {args.output} | v{manifest['version']} | {manifest['sha256']}")


if __name__ == "__main__":
    main()
