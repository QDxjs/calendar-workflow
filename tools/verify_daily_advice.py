"""Verify advice geometry, exact approved previews and recorded batch content."""

from __future__ import annotations

import argparse
from collections import Counter
from datetime import date, timedelta
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter
from PySide6.QtWidgets import QApplication

from calendar_workflow.calendar_models import CalendarPage
from calendar_workflow.daily_advice import advice_for_quote
from calendar_workflow.generate import APP_VERSION, LAYOUT_LABELS, RENDERERS, metadata, prepare_replay, write_batch
from calendar_workflow.launcher import plan_pages
from calendar_workflow.quote_library import builtin_quotes


NAMESPACE = "{http://www.w3.org/2000/svg}"
NUMERIC = {"x", "y", "x1", "x2", "y1", "y2", "cx", "cy", "r", "width", "height",
           "font-size", "stroke-width", "letter-spacing", "dy"}


@lru_cache(maxsize=20000)
def measure(value, family, size, weight, spacing):
    font = QFont(family.split(",")[0].strip("'\""))
    font.setPointSizeF(size * 72 / QApplication.primaryScreen().logicalDotsPerInchY())
    font.setBold(weight == "bold")
    font.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, spacing)
    metrics = QFontMetricsF(font)
    bounds = metrics.tightBoundingRect(value)
    return metrics.horizontalAdvance(value), bounds.x(), bounds.y(), bounds.width(), bounds.height()


def text_boxes(element):
    family = element.get("font-family", "'FangSong','SimSun',serif")
    size, spacing = float(element.get("font-size", "24")), float(element.get("letter-spacing", "0"))
    anchor = element.get("text-anchor", "start")
    position, baseline = float(element.get("x", "0")), float(element.get("y", "0"))
    result = []
    for node in list(element) or [element]:
        if node is not element:
            position = float(node.get("x", position))
            baseline = float(node.get("y", baseline)) + float(node.get("dy", "0"))
        value = node.text or ""
        if not value.strip():
            continue
        advance, left, top, width, height = measure(value, family, size, element.get("font-weight", "normal"), spacing)
        origin = position - (advance / 2 if anchor == "middle" else advance if anchor == "end" else 0)
        result.append((origin + left, baseline + top, origin + left + width, baseline + top + height))
    return result


def group(root, role):
    result = root.find(f"{NAMESPACE}g[@data-role='{role}']")
    if result is None:
        raise ValueError(f"Missing {role}")
    return result


def geometry(root, layout):
    header = group(root, "advice")
    boxes = [box for element in header for box in text_boxes(element)]
    bounds = (min(box[0] for box in boxes), min(box[1] for box in boxes),
              max(box[2] for box in boxes), max(box[3] for box in boxes))
    if bounds[0] < 0 or bounds[1] < 0 or bounds[2] > 1122 or bounds[3] > 1402:
        raise ValueError(f"Advice leaves the canvas: {layout}")
    own_text = set(header.iter(f"{NAMESPACE}text"))
    for element in root.iter(f"{NAMESPACE}text"):
        if element in own_text:
            continue
        for other in text_boxes(element):
            if min(bounds[2], other[2]) - max(bounds[0], other[0]) > 0.5 and \
                    min(bounds[3], other[3]) - max(bounds[1], other[1]) > 0.5:
                raise ValueError(f"Advice overlaps another label: {layout}: {element.text}")
    if layout == "D":
        margin = min(235 - max(math.hypot(horizontal - 696, vertical - 115)
                              for horizontal in (box[0], box[2]) for vertical in (box[1], box[3])) for box in boxes)
        if margin < 18 or bounds[2] > 656 or bounds[1] < 24:
            raise ValueError("D advice leaves the light half of the circle")
    else:
        margin = None
    return margin


def canonical(element):
    attributes = tuple(sorted((key, float(value) if key in NUMERIC else value)
                              for key, value in element.attrib.items() if not key.startswith("data-")))
    return (element.tag, attributes, (element.text or "").strip(), tuple(canonical(child) for child in element))


def sheet(pages, batch, destination):
    image = QImage(1458, 1998, QImage.Format.Format_RGB32)
    image.fill(QColor("#e7e5df"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    painter.setPen(QColor("#3c3b37"))
    painter.setFont(QFont("Microsoft YaHei", 18))
    painter.drawText(QRect(24, 12, 1400, 40), f"{APP_VERSION} · 九版式实际导出 · 宜忌同款仿宋 · D 版竖排入圆")
    for index, page in enumerate(pages):
        left, top = 24 + index % 3 * 470, 62 + index // 3 * 630
        painter.setFont(QFont("Microsoft YaHei", 12))
        painter.drawText(QRect(left, top, 450, 30), Qt.AlignmentFlag.AlignCenter,
                         f"{page.layout} · {LAYOUT_LABELS[page.layout]}")
        painter.drawImage(QRect(left, top + 36, 450, 562),
                          QImage(str(batch / "png" / f"{page.basename}.png")))
    painter.end()
    if not image.save(str(destination)):
        raise RuntimeError("Cannot save layout contact sheet")


def approved_previews(directory, output):
    layer_checks, image_checks, total_pages = 0, 0, 0
    samples = sorted((directory / "assets").glob("*.js"))
    if len(samples) != 7:
        raise ValueError(f"Expected seven approved preview samples, found {len(samples)}")
    for path in samples:
        payload = path.read_text(encoding="utf-8")
        prefix = "window.calendarReview.samples.push("
        if not payload.startswith(prefix) or not payload.rstrip().endswith(");"):
            raise ValueError("Unrecognized approved gallery asset")
        sample = json.loads(payload[len(prefix):].rstrip()[:-2])
        pages = [CalendarPage(date.fromisoformat(sample["date"]), layout, layout,
                              sample["quote"], sample["source"], sample["quote_id"],
                              "制作者署名测试" if sample["key"] == "creator" else "",
                              advice_kind=sample["advice"]["kind"], advice_text=sample["advice"]["text"])
                 for layout in RENDERERS]
        batch = output / f"approved-{sample['key']}"
        write_batch(pages, batch, seed=17, on_progress=lambda *_: None)
        if prepare_replay(batch / "manifest.csv") != (pages, 17):
            raise ValueError("Approved sample manifest changed after replay")
        for page in pages:
            filename = f"{sample['key']}-{page.layout}-advice"
            expected = ET.parse(directory / "output/svg" / f"{filename}.svg").getroot()
            actual = ET.parse(batch / "svg" / f"{page.basename}.svg").getroot()
            if Counter(map(canonical, expected)) != Counter(map(canonical, actual)):
                raise ValueError(f"Production SVG differs from the approved preview: {filename}")
            layer_checks += 1
            before = (directory / "output/png" / f"{filename}.png").read_bytes()
            after = (batch / "png" / f"{page.basename}.png").read_bytes()
            if hashlib.sha256(before).digest() != hashlib.sha256(after).digest():
                raise ValueError(f"Production PNG differs from the approved preview: {filename}")
            image_checks += 1
        sheet(pages, batch, output / f"overview-{sample['key']}.png")
        total_pages += len(pages)
    return {"svg_layer_matches": layer_checks, "identical_png_files": image_checks, "pages": total_pages}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--approved-preview", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    for filename in ("msyh.ttc", "msyhbd.ttc", "simfang.ttf", "simsun.ttc", "times.ttf", "timesbd.ttf", "timesi.ttf"):
        font = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / filename
        if font.is_file():
            QFontDatabase.addApplicationFont(str(font))
    checks, circle_margin = 0, 235.0
    quotes = builtin_quotes()
    for quote in quotes:
        advice = advice_for_quote(quote["quote"], quote["source"], quote["quote_id"])
        if not advice:
            raise ValueError("An active quotation has no exact advice pair")
        for layout, renderer in RENDERERS.items():
            root = ET.fromstring(renderer(metadata(date(2027, 1, 1), layout, quote["quote"], quote["source"], **advice)))
            margin = geometry(root, layout)
            if margin is not None:
                circle_margin = min(circle_margin, margin)
            checks += 1
    footer_checks = 0
    for offset in range(7):
        pages = plan_pages([date(2027, 1, 1) + timedelta(days=offset)], [quotes[0]], "+".join(RENDERERS), selected_quote=quotes[0])
        for page in pages:
            for creator in ("", "制作者署名测试"):
                root = ET.fromstring(RENDERERS[page.layout](metadata(page.target_date, page.layout, page.quote, page.source,
                                      creator, page.advice_kind, page.advice_text, page.advice_method)))
                geometry(root, page.layout)
                footer = group(root, "footer-weekday")[0]
                box = text_boxes(footer)[0]
                if abs((box[0] + box[2]) / 2 - 561) > 2:
                    raise ValueError("Footer weekday is off-center")
                footer_checks += 1
    report = {"version": APP_VERSION, "active_quotes": len(quotes), "advice_geometry_checks": checks,
              "d_minimum_circle_margin_px": round(circle_margin, 2), "footer_checks": footer_checks}
    if args.approved_preview:
        report["approved_preview_comparison"] = approved_previews(args.approved_preview, args.output)
    else:
        pages = plan_pages([date(2027, 1, 1)], [quotes[0]], "+".join(RENDERERS), selected_quote=quotes[0])
        batch = args.output / "native-nine-layouts"
        write_batch(pages, batch, seed=17, on_progress=lambda *_: None)
        sheet(pages, batch, args.output / "overview-yi.png")
    (args.output / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    app.processEvents()
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
