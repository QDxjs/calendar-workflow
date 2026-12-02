"""Apply reviewed corpus decisions with a complete backup and UUID audit trail."""

from __future__ import annotations

import argparse
import collections
import copy
import csv
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from calendar_workflow.quote_library import _inspect_entries, display_attribution, normalize_quote_key


CATEGORIES = ("b", "d", "h", "k")
REPLACEMENTS = {
    "b:14": {"hitokoto": [("说再多的慌", "说再多的谎")]},
    "b:70": {"from": [("DEAMON", "DEMON")]},
    "d:30": {"hitokoto": [("过的象", "过得像"), ("静静的", "静静地")]},
    "d:67": {"hitokoto": [("低墒", "低熵"), ("低嫡", "低熵")]},
    "d:85": {"hitokoto": [("笑的最灿烂", "笑得最灿烂")]},
    "d:91": {"from_who": [("安如意", "安意如")]},
    "d:99": {"from": [("解忧杂货铺", "解忧杂货店")]},
    "d:150": {"hitokoto": [("长如夜", "如长夜")]},
    "d:155": {"hitokoto": [("永远的负责", "永远地负责")]},
    "d:196": {"hitokoto": [("握的太紧", "握得太紧")]},
    "d:266": {"from": [("绝对有问题", "果然有问题")]},
    "d:312": {"hitokoto": [("并非再生", "并非生")]},
    "d:341": {"hitokoto": [("置他人与不幸", "置他人于不幸")]},
    "d:363": {"hitokoto": [("人心心里", "人心里")]},
    "d:370": {"hitokoto": [("笑的像", "笑得像")]},
    "d:389": {"hitokoto": [("深处暖春", "身处暖春")]},
    "d:434": {"hitokoto": [("这是在是", "这实在是")]},
    "d:441": {"hitokoto": [("累了 的时候", "累了的时候"), ("我在这 里", "我在这里")]},
    "d:446": {"hitokoto": [("以命相博", "以命相搏")]},
    "d:463": {"hitokoto": [("Fhatgn", "fhtagn")]},
    "d:508": {"hitokoto": [("黑色眼睛", "黑色的眼睛")]},
    "d:568": {"hitokoto": [("自己的会传记", "自己的传记")]},
    "d:607": {"hitokoto": [("徐徐多多", "许许多多")]},
    "d:621": {"from_who": [("布劳提恩", "布劳提根")]},
    "d:622": {"from_who": [("布劳提恩", "布劳提根")]},
    "d:623": {"from_who": [("布劳提恩", "布劳提根")]},
    "d:679": {"hitokoto": [("爱这点什么", "爱着点什么")]},
    "d:744": {"from": [("途径", "途经")]},
    "d:838": {"hitokoto": [("枯汁", "苦汁")]},
    "d:892": {"hitokoto": [("痛苦遍不复存在", "痛苦便不复存在")]},
    "d:969": {"hitokoto": [("能能够", "能够")]},
    "d:970": {"hitokoto": [("不知为向", "不知为何")]},
    "d:976": {"hitokoto": [("我们之前的距离", "我们之间的距离")]},
    "d:1010": {"from_who": [("罗兰.罗曼", "罗曼·罗兰")]},
    "d:1011": {"hitokoto": [("暮然回首", "蓦然回首")]},
    "d:1023": {"from_who": [("雉楚", "稚楚")]},
    "d:1047": {"hitokoto": [("曾今", "曾经")]},
    "d:1108": {"hitokoto": [("低墒", "低熵"), ("低嫡", "低熵")]},
    "d:1121": {"hitokoto": [("围着着", "围着"), ("带着稍微有点大的手套", "戴着稍微有点大的手套")]},
    "d:1130": {"hitokoto": [("料想得", "料得"), ("明夜月", "明月夜")]},
    "d:1145": {"hitokoto": [("横有八方", "横有八荒")]},
    "d:1177": {"from": [("银床渐沥", "银床淅沥")]},
    "d:1231": {"hitokoto": [("契河夫", "契诃夫")]},
    "d:1243": {"from": [("席慕容", "席慕蓉")], "from_who": [("席慕容", "席慕蓉")]},
    "d:1279": {"hitokoto": [("败的漂亮", "败得漂亮"), ("走的洒脱", "走得洒脱")]},
    "d:1343": {"hitokoto": [("在与", "在于")]},
    "d:1347": {"from": [("云雀叫了一整天》", "云雀叫了一整天")]},
    "d:1364": {"from_who": [("埃克苏佩", "埃克苏佩里")]},
    "d:1383": {"hitokoto": [("限之死地", "陷之死地")]},
    "d:1545": {"hitokoto": [("意识百折不挠", "意志百折不挠")]},
    "d:1559": {"hitokoto": [("与某个长夜", "于某个长夜")]},
    "d:1578": {"hitokoto": [("编制谎言", "编织谎言")]},
    "d:1607": {"hitokoto": [("身处这长夜", "身处的长夜")]},
    "d:1622": {"hitokoto": [("人之道为而不争", "圣人之道为而不争")]},
    "d:1712": {"from_who": [("席慕容", "席慕蓉")]},
    "d:1736": {"hitokoto": [("抽刀", "抽刃")]},
    "d:1748": {"hitokoto": [("人眼旁观", "冷眼旁观")]},
    "d:1779": {"hitokoto": [("冰峰的深海", "冰封的深海")]},
    "d:1793": {"hitokoto": [("如期所发生", "如其所发生")]},
    "d:1824": {"hitokoto": [("神弛", "神驰")]},
    "d:1993": {"from": [("我喜欢你的人设", "我只喜欢你的人设")]},
    "d:2001": {"from_who": [("卖香鸡呢", "麦香鸡呢")]},
    "h:9": {"from": [("想加你", "想见你")]},
    "h:80": {"from": [("飞驰认识", "飞驰人生")]},
    "h:111": {"hitokoto": [("活的潇洒", "活得潇洒")]},
    "h:116": {"hitokoto": [("过早的品尝", "过早地品尝")]},
    "h:137": {"hitokoto": [("为难当前", "危难当前")]},
    "k:174": {"hitokoto": [("真理变会", "真理便会")]},
    "k:187": {"hitokoto": [("一颗原木", "一根原木")]},
    "k:206": {"from": [("关于如何正确处理", "关于正确处理")]},
    "k:224": {"hitokoto": [("它的悲剧", "它的喜剧")]},
}
EXACT_VALUES = {
    "d:150": {"from": "雪中悍刀行", "from_who": "烽火戏诸侯"},
    "d:312": {"from": "挪威的森林", "from_who": "村上春树"},
    "d:484": {"from": "某某"},
    "d:508": {"from": "一代人", "from_who": "顾城"},
    "d:718": {"from_who": "荷尔德林"},
    "d:800": {"hitokoto": "Hell is empty, and all the devils are here."},
    "d:985": {"hitokoto": "月色与雪色之间，你是第三种绝色。"},
    "d:1007": {"hitokoto": "To be, or not to be, that is the question."},
    "d:1193": {"hitokoto": "凡是过去，皆为序章。"},
    "d:1274": {"from": "被窝是青春的坟墓", "from_who": "七堇年"},
    "d:1354": {"from": "再论雷峰塔的倒掉", "from_who": "鲁迅", "hitokoto": "悲剧将人生的有价值的东西毁灭给人看。"},
    "d:1370": {"from": "温德米尔夫人的扇子"},
    "d:1622": {"from": "道德经·第八十一章", "from_who": "老子"},
    "d:1763": {"hitokoto": "悄悄的我走了，正如我悄悄的来；我挥一挥衣袖，不带走一片云彩。"},
    "h:54": {"hitokoto": "Have you ever danced with the devil in the pale moonlight?"},
    "h:102": {"from": "许愿神龙", "from_who": None},
    "k:46": {"from": "人生的智慧"},
}
SWAPS = {"d:571", "d:700", "k:29"}
FORMAT_REPAIRS = {"d:888", "d:890", "d:1448", "h:110", "k:52"}
EXTRA_SOURCES = [
    {"keys": ["d:1274"], "url": "https://www.chinawriter.com.cn/n1/2018/0612/c405057-30052399.html", "scope": "作者访谈支持七堇年姓名及《被窝是青春的坟墓》书名；未据此统一明天／明日等引文差异。"},
    {"keys": ["k:206"], "url": "https://fuwu.12371.cn/2013/08/19/ARTI1376892293655966_6.shtml", "scope": "原作第五部分支持篇名及世界观的转变原句。"},
    {"keys": ["h:80"], "url": "https://www.1905.com/mdb/film/2244569/", "scope": "电影频道作品资料仅核对《飞驰人生》片名与导演，未据此逐字校勘台词。"},
    {"keys": ["k:46"], "url": "https://www.yilinzazhi.com/2021/yl202110/2021102280.html", "scope": "《意林》节选明确注明《人生的智慧》及相邻自身拥有内容；未逐字统一不同译本。"},
]


def encode_json(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def checksum(value):
    return hashlib.sha256(value).hexdigest()


def tidy(entry):
    entry = copy.deepcopy(entry)
    punctuation = {",": "，", ":": "：", ";": "；", "?": "？", "!": "！"}
    for field in ("hitokoto", "from", "from_who"):
        value = entry.get(field)
        if not isinstance(value, str):
            continue
        value = value.replace("\u200b", "").replace("\ufeff", "").strip()
        if re.search(r"[\u3400-\u9fff]", value) and not re.search(r"[\u3040-\u30ff]", value):
            value = re.sub(r"[,:;?!]", lambda match: punctuation[match.group()] if (match.start() and re.match(r"[\u3400-\u9fff]", value[match.start() - 1])) or (match.end() < len(value) and re.match(r"[\u3400-\u9fff]", value[match.end()])) else match.group(), value)
            value = re.sub(r"\.{2,}", "……", value)
            value = re.sub(r" +([，。；：？！])", r"\1", value)
            value = re.sub(r"([，。；：？！]) +(?=[\u3400-\u9fff])", r"\1", value)
        entry[field] = value
    entry["length"] = len(entry["hitokoto"])
    return entry


def curate(audit, apply):
    summary = json.loads((audit / "summary.json").read_text(encoding="utf-8"))
    findings = json.loads((audit / "findings.json").read_text(encoding="utf-8"))
    evidence = json.loads((audit / "evidence.json").read_text(encoding="utf-8"))
    destination = audit / "remediation"
    destination.mkdir(exist_ok=True)
    stage = destination / "staged-hitokoto"
    stage.mkdir(exist_ok=True)
    source = ROOT / "data" / "hitokoto"
    originals = {}
    old_bytes = {}
    for item in summary["files"]:
        path = source / item["file"]
        content = path.read_bytes()
        if checksum(content) != item["sha256"]:
            raise ValueError(f"Original corpus has drifted: {path.name}")
        old_bytes[path.name] = content
        for index, entry in enumerate(json.loads(content), 1):
            originals[f"{path.stem}:{index}"] = entry
    if len(originals) != 2631:
        raise ValueError("Unexpected original corpus size.")
    repaired_keys = set(REPLACEMENTS) | set(EXACT_VALUES) | SWAPS | FORMAT_REPAIRS
    flagged = collections.defaultdict(list)
    for finding in findings:
        flagged[finding["key"]].append(finding)
    removed = {key for key in flagged if key not in repaired_keys}
    removed_texts = {normalize_quote_key(originals[key]["hitokoto"]) for key in removed}
    removed.update(key for key, entry in originals.items() if normalize_quote_key(entry["hitokoto"]) in removed_texts)
    changed = {}
    duplicates = {}
    kept = {}
    normalized = {}
    for key, original in originals.items():
        if key in removed:
            continue
        entry = copy.deepcopy(original)
        for field, pairs in REPLACEMENTS.get(key, {}).items():
            for before, after in pairs:
                if before not in entry[field]:
                    raise ValueError(f"Correction target drifted: {key}:{field}:{before}")
                entry[field] = entry[field].replace(before, after)
        if key in SWAPS:
            entry["from"], entry["from_who"] = entry["from_who"], entry["from"]
        entry.update(EXACT_VALUES.get(key, {}))
        if key == "d:890":
            entry["hitokoto"] += "”"
        entry = tidy(entry)
        if entry != original:
            changed[key] = entry
        normalized_key = normalize_quote_key(entry["hitokoto"])
        if normalized_key in normalized:
            duplicates[key] = normalized[normalized_key]
            continue
        normalized[normalized_key] = key
        kept[key] = entry
    blocked = removed | set(duplicates)
    fixed = {entry["uuid"]: {field: entry.get(field) for field in ("hitokoto", "from", "from_who")} for key, entry in changed.items() if key in kept}
    payloads = {f"{category}.json": encode_json([entry for key, entry in kept.items() if key.startswith(category + ":")]) for category in CATEGORIES}
    candidates = []
    for entry in kept.values():
        attribution = display_attribution(entry["from"], entry.get("from_who"))
        if entry["from"].strip() and attribution:
            candidates.append((entry["uuid"], {"name": entry["hitokoto"], "from": attribution, "_id": entry["uuid"]}))
    active = _inspect_entries(candidates, allow_empty=True).quotes
    active_ids = {entry["quote_id"] for entry in active}
    active_digest = checksum(json.dumps(active, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    policy = {"schema_version": 1, "reviewed_on": "2026-12-01", "upstream_commit": "1ecfe5ac1550ac928396c80153efa3d342198b02", "source_note": "Locally curated derivative; see docs/corpus-curation-2026-12-01.md. No upstream correction is implied.", "original_sha256": {item["file"]: item["sha256"] for item in summary["files"]}, "files": {name: {"sha256": checksum(content), "records": len(json.loads(content))} for name, content in payloads.items()}, "active_count": len(active), "active_sha256": active_digest, "blocked_uuids": sorted(originals[key]["uuid"] for key in blocked), "fixed_records": fixed}
    for name, content in payloads.items():
        (stage / name).write_bytes(content)
    (stage / "CURATION.json").write_bytes(encode_json(policy))
    original_archive = destination / "original-corpus-before-curation.zip"
    if not original_archive.exists():
        with zipfile.ZipFile(original_archive, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
            for name, content in old_bytes.items():
                bundle.writestr(name, content)
            bundle.write(source / "AGPL-3.0.txt", "AGPL-3.0.txt")
            bundle.write(ROOT / "docs/HITOKOTO_SOURCE.md", "SOURCE.md")
    decisions = []
    for key, original in originals.items():
        if key in removed:
            action = "removed_unresolved" if key in flagged else "removed_same_text_as_unresolved"
        elif key in duplicates:
            action = "removed_duplicate_after_correction"
        elif key in changed:
            action = "corrected"
        else:
            action = "unchanged"
        if action == "unchanged" and key not in flagged:
            continue
        decisions.append({"original_key": key, "uuid": original["uuid"], "action": action, "finding_ids": [item["finding_id"] for item in flagged[key]], "reasons": [item["reason"] for item in flagged[key]], "duplicate_of": originals[duplicates[key]]["uuid"] if key in duplicates else None, "before": original, "after": kept.get(key), "active_after": original["uuid"] in active_ids})
    outcome = {"reviewed_on": "2026-12-01", "original_records": len(originals), "remaining_records": len(kept), "active_records": len(active), "active_sha256": active_digest, "corrected_records_retained": sum(key in kept for key in changed), "removed_unresolved_records": len(removed), "removed_duplicate_records": len(duplicates), "resolved_findings": len(findings), "removed_uuid_count": len(blocked), "counts": {category: policy["files"][f"{category}.json"]["records"] for category in CATEGORIES}, "action_counts": dict(collections.Counter(item["action"] for item in decisions)), "files": policy["files"]}
    assert {finding["finding_id"] for finding in findings} == {identifier for decision in decisions for identifier in decision["finding_ids"]}
    (destination / "decisions.json").write_bytes(encode_json(decisions))
    (destination / "summary.json").write_bytes(encode_json(outcome))
    (destination / "verification_sources.json").write_bytes(encode_json(evidence + EXTRA_SOURCES))
    with (destination / "修正删除明细.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["原定位", "UUID", "处理", "问题编号", "原正文", "新正文", "原出处", "新出处", "原人物", "新人物", "仍可选用", "依据"])
        writer.writeheader()
        for item in decisions:
            after = item["after"] or {}
            writer.writerow({"原定位": item["original_key"], "UUID": item["uuid"], "处理": item["action"], "问题编号": ";".join(item["finding_ids"]), "原正文": item["before"]["hitokoto"], "新正文": after.get("hitokoto", ""), "原出处": item["before"]["from"], "新出处": after.get("from", ""), "原人物": item["before"].get("from_who") or "", "新人物": after.get("from_who") or "", "仍可选用": "是" if item["active_after"] else "否", "依据": "；".join(item["reasons"]) or ("确认同文重复，保留较早校订记录" if item["duplicate_of"] else "不可见字符、首尾空白或中文标点定点规范")})
    if apply:
        for name in (*payloads, "CURATION.json"):
            target = source / name
            temporary = source / (name + ".curating")
            temporary.write_bytes((stage / name).read_bytes())
            temporary.replace(target)
        manifest_path = ROOT / "third_party" / "manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for name, content in payloads.items():
            record = manifest["files"][f"data/hitokoto/{name}"]
            record["upstream_sha256"] = policy["original_sha256"][name]
            record["sha256"] = checksum(content)
            record["modifications"] = "Reviewed local corrections and removals, 2026-12-01; see data/hitokoto/CURATION.json."
        manifest["files"]["data/hitokoto/CURATION.json"] = {"sha256": checksum((stage / "CURATION.json").read_bytes()), "source": "Local review policy documented in docs/corpus-curation-2026-12-01.md"}
        manifest_path.write_bytes(encode_json(manifest))
    print(json.dumps(outcome, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit", type=Path, required=True)
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    curate(args.audit.resolve(), args.apply)


if __name__ == "__main__":
    main()
