"""Load offline editorial advice only for an exact quotation snapshot."""

from __future__ import annotations

from functools import lru_cache
import hashlib
import json
from pathlib import Path
import re
import sys


RESOURCE_ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
ADVICE_PATH = RESOURCE_ROOT / "data" / "hitokoto" / "DAILY_ADVICE.json"
ADVICE_TEXT = re.compile(r"[\u3400-\u9fff]{2,8}")
ADVICE_METHODS = frozenset({"semantic", "keyword", "custom"})
LINE_CAPACITIES = {"B": 5, "D": 7, "E": 6}


def snapshot_key(quote: str, source: str) -> str:
    payload = json.dumps([quote, source], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def validate_advice(kind: str, text: str, method: str = "") -> None:
    if not kind and not text and not method:
        return
    if kind not in {"yi", "ji"} or not isinstance(text, str) or ADVICE_TEXT.fullmatch(text) is None:
        raise ValueError("宜忌须同时填写类型 yi/ji 和 2–8 个汉字的内容。")
    if method and method not in ADVICE_METHODS:
        raise ValueError("宜忌配对方式须为 semantic、keyword 或 custom。")


@lru_cache(maxsize=1)
def advice_catalog() -> dict:
    try:
        catalog = json.loads(ADVICE_PATH.read_text(encoding="utf-8"))
        if catalog["schema_version"] != 1 or not catalog["records"]:
            raise ValueError("Invalid advice catalog")
        records = catalog["records"]
        if len(records) != catalog["alignment"]["active_records"]:
            raise ValueError("Advice count mismatch")
        by_id, by_snapshot = {}, {}
        for record in records:
            validate_advice(record["kind"], record["text"], record["method"])
            identifier, key = record["quote_id"], record["snapshot_sha256"]
            if not isinstance(identifier, str) or not identifier or identifier in by_id:
                raise ValueError("Duplicate or invalid advice UUID")
            if not isinstance(key, str) or re.fullmatch(r"[0-9a-f]{64}", key) is None or key in by_snapshot:
                raise ValueError("Duplicate or invalid advice snapshot")
            by_id[identifier] = record
            by_snapshot[key] = record
        breaks = catalog["line_breaks"]
        if set(breaks) != set(LINE_CAPACITIES):
            raise ValueError("Missing advice line breaks")
        for layout, values in breaks.items():
            capacity = LINE_CAPACITIES[layout]
            for value, position in values.items():
                if (not isinstance(value, str) or value[:1] not in {"宜", "忌"}
                        or ADVICE_TEXT.fullmatch(value[1:]) is None or type(position) is not int
                        or not 2 <= position < len(value)
                        or max(position, len(value) - position) > capacity):
                    raise ValueError("Invalid advice line break")
    except (OSError, UnicodeError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise ValueError("内置宜忌数据缺失或损坏，请重新完整解压软件包。") from exc
    return {"by_id": by_id, "by_snapshot": by_snapshot, "line_breaks": breaks}


def advice_for_quote(quote: str, source: str, quote_id: str = "") -> dict[str, str]:
    catalog = advice_catalog()
    key = snapshot_key(quote, source)
    record = catalog["by_id"].get(quote_id) if quote_id else catalog["by_snapshot"].get(key)
    if record is None or record["snapshot_sha256"] != key:
        return {}
    return {"advice_kind": record["kind"], "advice_text": record["text"], "advice_method": record["method"]}


def advice_lines(kind: str, text: str, layout: str) -> list[str]:
    validate_advice(kind, text)
    value = ("宜" if kind == "yi" else "忌") + text
    capacity = LINE_CAPACITIES.get(layout, len(value))
    if len(value) <= capacity:
        return [value]
    position = advice_catalog()["line_breaks"][layout].get(value, (len(value) + 1) // 2)
    return [value[:position], value[position:]]
