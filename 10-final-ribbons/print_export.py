#!/usr/bin/env python3
"""
Print-ready ribbon exporter.
Usage:
  python3 print_export.py --mode print --input 04-normalized-svgs --output 10-final-ribbons
"""
import argparse, re
from pathlib import Path

VIEW_W, VIEW_H = 1024, 280
MIN_STROKE = 1.5  # user units on 1024×280 canvas; scales with resize

def make_print_svg(src_text: str, fabric: bool = False) -> str:
    text = src_text
    if not fabric:
        text = re.sub(r'<g[^>]*id="fabric"[^>]*>.*?</g>', '', text, flags=re.S)
        text = re.sub(r'<pattern[^>]*id="fabric"[^>]*>.*?</pattern>', '', text, flags=re.S)
    # enforce minimum outline (scales with resize)
    text = re.sub(
        r'stroke-width="[^"]*"',
        f'stroke-width="{MIN_STROKE}"',
        text
    )
    return text

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fabric", action="store_true", help="Include fabric texture (decided at print time)")
    p.add_argument("--input", default="04-normalized-svgs")
    p.add_argument("--output", default="10-final-ribbons")
    args = p.parse_args()

    src = Path(args.input)
    dst = Path(args.output)
    dst.mkdir(exist_ok=True)

    count = 0
    for svg in src.glob("*.svg"):
        text = svg.read_text()
        out = make_print_svg(text, fabric=args.fabric)
        (dst / svg.name).write_text(out)
        count += 1
    print(f"Exported {count} ribbons in {args.mode} mode → {dst}")

if __name__ == "__main__":
    main()
