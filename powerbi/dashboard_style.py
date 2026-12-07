"""Shared Power BI dashboard styling helpers.

The PBIX builder creates the data model and native visuals.  These helpers
then apply a consistent, recruiter-friendly report design: a deep-navy
header, white analytical panels, strong accent colours, readable titles and
subtitles, and source/insight text boxes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from pbix_mcp import server

NAVY = "#0B1F3A"
NAVY_2 = "#12365E"
INK = "#172B45"
MUTED = "#64748B"
CANVAS = "#EEF3F8"
PANEL = "#FFFFFF"
GRID = "#D9E4F0"
TEAL = "#0EA5A4"
CYAN = "#0891B2"
CORAL = "#F97316"
AMBER = "#F5B301"
VIOLET = "#7C3AED"
PINK = "#DB2777"
GREEN = "#16A34A"


def _check(result: str) -> dict:
    """Raise if a pbix-mcp editing operation reports failure."""
    try:
        payload = json.loads(result)
    except json.JSONDecodeError:
        return {"message": result}
    if payload.get("success") is False:
        raise RuntimeError(payload.get("message", result))
    warnings = payload.get("warnings") or []
    # Formatting warnings usually mean a property was ignored.  Treat them as
    # build failures so the dashboard never silently loses its design.
    if warnings:
        raise RuntimeError(f"PBIX formatting warning: {warnings}")
    return payload


def panel(title: str | None = None, subtitle: str | None = None,
          accent: str = TEAL) -> dict:
    fmt = {
        "background": {"color": PANEL, "transparency": 0},
        "border": {"show": True, "color": GRID, "radius": 14, "width": 1},
        "dropShadow": {"show": True, "color": "#B8C7DA", "blur": 8,
                       "distance": 2, "transparency": 55},
        "padding": 12,
        "visualHeader": {"show": False},
        "divider": {"show": True, "color": accent, "width": 2, "style": "solid"},
    }
    if title:
        fmt["title"] = {
            "show": True, "text": title, "fontSize": 15, "color": NAVY,
            "fontFamily": "Segoe UI", "bold": True,
        }
    else:
        fmt["title"] = {"show": False}
    if subtitle:
        fmt["subtitle"] = {
            "show": True, "text": subtitle, "fontSize": 10,
            "color": MUTED, "fontFamily": "Segoe UI",
        }
    return fmt


def kpi(accent: str) -> dict:
    fmt = panel(accent=accent)
    fmt.update({
        "labels": {
            "show": True, "fontSize": 28, "color": NAVY,
            "fontFamily": "Segoe UI",
        },
        "categoryLabels": {
            "show": True, "fontSize": 11, "color": MUTED,
            "fontFamily": "Segoe UI",
        },
    })
    return fmt


def chart(title: str, subtitle: str, colors: list[str], *,
          data_labels: bool = True, display_units: str | None = None,
          decimal_places: int = 0, line: bool = False,
          donut: bool = False) -> dict:
    fmt = panel(title, subtitle, colors[0])
    fmt.update({
        "dataColors": colors,
        "legend": {"show": False},
        "dataLabels": {
            "show": data_labels, "fontSize": 9, "color": INK,
            "decimalPlaces": decimal_places,
        },
        "categoryAxis": {
            "show": True, "fontSize": 10, "color": INK,
            "gridlineShow": False,
        },
        "valueAxis": {
            "show": True, "fontSize": 10, "color": MUTED,
            "gridlineShow": True,
        },
    })
    if display_units:
        fmt["dataLabels"]["displayUnits"] = display_units
        fmt["valueAxis"]["displayUnits"] = display_units
    if line:
        fmt["line"] = {
            "lineStyle": "solid", "strokeWidth": 3,
            "showMarker": True, "markerShape": "circle", "markerSize": 5,
        }
    if donut:
        fmt["slices"] = {"innerRadius": 58}
        fmt["legend"] = {"show": True, "position": "right", "fontSize": 10,
                         "color": INK}
    return fmt


def slicer(title: str, accent: str = TEAL) -> dict:
    fmt = panel(title, None, accent)
    fmt["general"] = {
        "outlineColor": accent,
        "outlineWeight": 1,
    }
    return fmt


def table(title: str, subtitle: str, accent: str = TEAL) -> dict:
    fmt = panel(title, subtitle, accent)
    fmt.update({
        "columnHeaders": {
            "bold": True, "fontSize": 11, "fontFamily": "Segoe UI",
            "fontColor": "#FFFFFF", "backColor": NAVY_2,
        },
        "values": {
            "fontSize": 10, "fontFamily": "Segoe UI", "fontColor": INK,
            "backColorPrimary": "#FFFFFF", "backColorSecondary": "#F3F7FB",
            "wordWrap": True,
        },
        "grid": {
            "gridHorizontal": True, "gridVertical": False,
            "outlineColor": GRID, "rowPadding": 4,
        },
        "total": {"show": False},
    })
    return fmt


def _textbox_config(lines: list[dict]) -> dict:
    paragraphs = []
    for line in lines:
        style = {
            "fontFamily": line.get("fontFamily", "Segoe UI"),
            "fontSize": f"{line.get('size', 12)}pt",
            "color": line.get("color", INK),
        }
        if line.get("bold"):
            style["fontWeight"] = "bold"
        if line.get("italic"):
            style["fontStyle"] = "italic"
        paragraphs.append({
            "textRuns": [{"value": line["text"], "textStyle": style}]
        })
    return {
        "singleVisual": {
            "visualType": "textbox",
            "objects": {
                "general": [{"properties": {"paragraphs": paragraphs}}]
            },
        }
    }


def style_report(path: Path, alias: str,
                 page_formats: list[list[dict]],
                 textboxes: list[dict]) -> str:
    """Apply page/visual formatting and add header/insight text boxes."""
    _check(server.pbix_open(str(path), alias))
    for page_index, formats in enumerate(page_formats):
        _check(server.pbix_format_page(
            alias, page_index,
            json.dumps({
                "background": {"color": CANVAS, "transparency": 0},
                "wallpaper": {"color": CANVAS, "transparency": 0},
            }),
        ))
        for visual_index, fmt in enumerate(formats):
            _check(server.pbix_format_visual(
                alias, page_index, visual_index, json.dumps(fmt)
            ))

    for box in textboxes:
        result = _check(server.pbix_add_visual(
            alias, box["page"], "textbox", box["x"], box["y"],
            box["width"], box["height"],
            json.dumps(_textbox_config(box["lines"])),
        ))
        match = re.search(r"\(index (\d+)\)", result.get("message", ""))
        if not match:
            raise RuntimeError(f"Could not determine textbox index: {result}")
        visual_index = int(match.group(1))
        fmt = {
            "title": {"show": False},
            "background": {
                "color": box.get("background", PANEL), "transparency": 0,
            },
            "border": {
                "show": True, "color": box.get("border", GRID),
                "radius": box.get("radius", 14), "width": 1,
            },
            "padding": box.get("padding", 14),
            "visualHeader": {"show": False},
        }
        _check(server.pbix_format_visual(
            alias, box["page"], visual_index, json.dumps(fmt)
        ))

    doctor = _check(server.pbix_doctor(alias))
    message = doctor.get("message", "")
    if "❌" in message:
        raise RuntimeError(message)
    _check(server.pbix_save(alias, str(path), overwrite=True, backup=False))
    return message
