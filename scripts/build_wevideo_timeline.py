#!/usr/bin/env python3
"""Convert Gemini's validated scene/timeline JSON into WeVideo timeline XML."""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlparse

MEDIA_TAGS = {"video", "image", "audio"}
TEXT_ATTRS = {"font", "fontSize", "color", "backgroundColor", "align", "valign", "width", "height"}
MEDIA_ATTRS = {"inPoint", "volume", "loopable", "left", "top", "right", "bottom", "width", "height"}


def safe_source(value: str) -> str:
    parsed = urlparse(str(value or ""))
    if parsed.scheme != "https" or not parsed.netloc or parsed.username or parsed.password:
        raise ValueError("Every video/image/audio source must be a public HTTPS URL without embedded credentials.")
    return str(value)


def build(data: dict) -> ET.Element:
    if not isinstance(data, dict):
        raise ValueError("Timeline plan must be a JSON object.")
    layers_data = data.get("layers")
    if not isinstance(layers_data, list) or not layers_data:
        raise ValueError("Timeline plan must include a non-empty layers array.")

    timeline = ET.Element("timeline", {"version": "1"})
    layers = ET.SubElement(timeline, "layers")
    item_count = 0
    for layer_data in layers_data:
        if not isinstance(layer_data, dict):
            raise ValueError("Each layer must be an object.")
        items = layer_data.get("items")
        if not isinstance(items, list) or not items:
            raise ValueError("Every layer must contain at least one item.")
        layer = ET.SubElement(layers, "layer")
        for item in items:
            if not isinstance(item, dict):
                raise ValueError("Every timeline item must be an object.")
            kind = str(item.get("type", "")).lower()
            if kind not in MEDIA_TAGS | {"text"}:
                raise ValueError(f"Unsupported timeline item type: {kind!r}")
            duration = item.get("duration_ms")
            if not isinstance(duration, int) or duration <= 0:
                raise ValueError("Every item requires positive integer duration_ms.")
            attrs = {"duration": str(duration)}
            allowed = TEXT_ATTRS if kind == "text" else MEDIA_ATTRS
            for key in allowed:
                value = item.get(key)
                if value is not None:
                    attrs[key] = str(value)
            if kind in MEDIA_TAGS:
                attrs["src"] = safe_source(item.get("src", ""))
            element = ET.SubElement(layer, kind, attrs)
            if kind == "text":
                text_value = str(item.get("text", ""))
                if not text_value.strip():
                    raise ValueError("Text items require non-empty text.")
                element.text = text_value
            item_count += 1

    if item_count == 0:
        raise ValueError("Timeline contains no items.")
    return timeline


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan-json", required=True, help="Gemini-authored timeline JSON")
    parser.add_argument("--output-xml", required=True)
    args = parser.parse_args()
    source = Path(args.plan_json)
    if not source.is_file() or source.stat().st_size == 0:
        raise ValueError(f"Timeline plan missing or empty: {source}")
    data = json.loads(source.read_text(encoding="utf-8"))
    root = build(data)
    target = Path(args.output_xml)
    target.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(root).write(target, encoding="unicode", xml_declaration=True)
    print(json.dumps({
        "status": "TIMELINE_XML_CREATED",
        "plan_json": str(source),
        "timeline_xml": str(target),
        "item_count": sum(1 for node in root.iter() if node.tag not in {"timeline", "layers", "layer"}),
        "rendered_video": False
    }, indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"AION_WEVVIDEO_TIMELINE_BLOCKED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise SystemExit(1)
