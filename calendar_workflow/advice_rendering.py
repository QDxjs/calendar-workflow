"""Render the approved advice header, year/month and centered weekday footer."""

from __future__ import annotations

from .daily_advice import advice_lines
from .svg_primitives import CREATOR_COLOR, INK, SANS, SERIF, esc, has_cjk, text


HEADER_SLOTS = {
    "A": (561, 108, "middle", 40, 3), "B": (690, 244, "start", 32, 2),
    "C": (561, 98, "middle", 36, 3), "E": (174, 106, "middle", 32, 2),
    "F": (561, 107, "middle", 40, 3), "G": (561, 160, "middle", 38, 3),
    "H": (561, 112, "middle", 38, 3), "I": (98, 100, "start", 36, 3),
}
PERIOD_SLOTS = {
    "A": (561, 184, "middle", 18), "B": (690, 330, "start", 16),
    "C": (561, 143, "middle", 18), "D": (970, 614, "start", 12),
    "E": (559, 104, "middle", 18), "F": (561, 170, "middle", 16),
    "G": (561, 200, "middle", 15), "H": (561, 156, "middle", 15),
    "I": (98, 145, "start", 15),
}
FOOTER_SLOTS = {
    "A": (1314, 24), "B": (1318, 24), "C": (1323, 22), "D": (1324, 20),
    "E": (1288, 22), "F": (1322, 24), "G": (1310, 24), "H": (1306, 24), "I": (1310, 22),
}


def advice_header(metadata: dict[str, object]) -> str:
    kind, value = str(metadata.get("advice_kind", "")), str(metadata.get("advice_text", ""))
    if not kind and not value:
        return ""
    layout = str(metadata["layout"])
    parts = advice_lines(kind, value, layout)
    if layout == "D":
        positions = [590] if len(parts) == 1 else [612, 566]
        baseline = 173 - 19 * (max(map(len, parts)) - 1)
        spans = "".join(
            f'<tspan x="{position}" y="{baseline + index * 38}">{esc(character)}</tspan>'
            for position, part in zip(positions, parts) for index, character in enumerate(part)
        )
        body = text(positions[0], baseline, "", 34).replace("</text>", spans + "</text>")
        placement = "d-circle"
    else:
        position, baseline, anchor, size, spacing = HEADER_SLOTS[layout]
        content = parts[0]
        if len(parts) > 1:
            baseline = {"B": 218, "E": 87}[layout]
            content = ""
        body = text(position, baseline, content, size, anchor=anchor, spacing=spacing)
        if len(parts) > 1:
            spans = "".join(f'<tspan x="{position}" y="{baseline + index * 38}">{esc(part)}</tspan>'
                            for index, part in enumerate(parts))
            body = body.replace("</text>", spans + "</text>")
        placement = "primary-weekday-slot"
    return (f'<g data-role="advice" data-kind="{esc(kind)}" data-text="{esc(value)}" '
            f'data-placement="{placement}" data-lines="{len(parts)}">{body}</g>')


def calendar_period(metadata: dict[str, object]) -> str:
    position, baseline, anchor, size = PERIOD_SLOTS[str(metadata["layout"])]
    day = metadata["date"]
    body = text(position, baseline, f"{day.year} 年 {day.month} 月", size,
                anchor=anchor, spacing=0.8, fill=CREATOR_COLOR)
    return f'<g data-role="calendar-period">{body}</g>'


def calendar_footer(metadata: dict[str, object]) -> str:
    layout = str(metadata["layout"])
    baseline, size = FOOTER_SLOTS[layout]
    body = text(561, baseline, metadata["weekday"], size, family=SANS, weight="bold", spacing=1)
    result = f'<g data-role="footer-weekday">{body}</g>'
    creator = str(metadata.get("creator", "")).strip()
    if creator:
        family = SERIF if has_cjk(creator) else "'Times New Roman',Georgia,serif"
        body = text(561, baseline + 30, creator, 12, family=family, fill=CREATOR_COLOR,
                    spacing=1.2 if has_cjk(creator) else 0.7, max_width=500)
        result += f'<g data-role="creator">{body}</g>'
    return result
