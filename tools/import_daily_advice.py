"""Align an editorial pairing JSONL with the current curated corpus by UUID."""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from calendar_workflow.daily_advice import LINE_CAPACITIES, snapshot_key, validate_advice
from calendar_workflow.quote_library import builtin_quotes


def build_catalog(pairing: Path, line_breaks: Path) -> dict:
    rows = [json.loads(line) for line in pairing.read_text(encoding="utf-8").splitlines() if line.strip()]
    by_id = {record["quote_id"]: record for record in rows}
    if len(rows) != len(by_id):
        raise ValueError("Pairing UUIDs must be unique")
    records, updated = [], 0
    for quote in builtin_quotes():
        original = by_id[quote["quote_id"]]
        advice = original["advice"]
        method = original.get("pairing_method", "semantic")
        validate_advice(advice["kind"], advice["text"], method)
        previous = original["quote_snapshot"]
        key = snapshot_key(quote["quote"], quote["source"])
        previous_key = snapshot_key(previous["text"], previous["source"])
        record = {"quote_id": quote["quote_id"], "snapshot_sha256": key,
                  "kind": advice["kind"], "text": advice["text"], "method": method,
                  "pair_id": original["pair_id"], "semantic_fit": original["semantic_fit"]}
        if key != previous_key:
            record["previous_snapshot_sha256"] = previous_key
            updated += 1
        records.append(record)
    wraps = json.loads(line_breaks.read_text(encoding="utf-8"))
    phrases = {("宜" if record["kind"] == "yi" else "忌") + record["text"] for record in records}
    breaks = {layout: {"".join(parts): len(parts[0]) for parts in wraps[layout]
                       if "".join(parts) in phrases} for layout in LINE_CAPACITIES}
    for layout, capacity in LINE_CAPACITIES.items():
        for phrase in phrases:
            if len(phrase) > capacity and phrase not in breaks[layout]:
                raise ValueError(f"Missing approved line break: {layout}: {phrase}")
    return {
        "schema_version": 1,
        "source": {"name": "corpus-pairs-v3", "sha256": hashlib.sha256(pairing.read_bytes()).hexdigest(),
                   "line_breaks_sha256": hashlib.sha256(line_breaks.read_bytes()).hexdigest()},
        "alignment": {"source_records": len(rows), "active_records": len(records),
                      "snapshots_updated": updated, "inactive_records_omitted": len(rows) - len(records),
                      "methods": dict(sorted(Counter(record["method"] for record in records).items()))},
        "line_breaks": breaks, "records": records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairing", type=Path, required=True)
    parser.add_argument("--line-breaks", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=ROOT / "data/hitokoto/DAILY_ADVICE.json")
    args = parser.parse_args()
    catalog = build_catalog(args.pairing, args.line_breaks)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(catalog["alignment"], ensure_ascii=False))


if __name__ == "__main__":
    main()
