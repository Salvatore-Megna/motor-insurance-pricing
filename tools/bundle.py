"""Unpack and reassemble a standalone dashboard, preserving its exact UTF-8 bytes.

The HTML is the source of truth. This avoids separate, potentially divergent copies
of the same aggregates. Use a fresh directory for each language.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
from pathlib import Path
import re
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BLOCKS = {
    "dashboard.css": (b"<style>", b"</style>"),
    "car.js": (b"<script>/*\nThe MIT License", b"</script>"),
    "aggregates.json": (b'<script id="data" type="application/json">', b"</script>"),
    "app.js": (b"<script>const EN=", b"</script>"),
}
DATA_HASH = "5c74f9e0e657bf497eae1dff5457e8814d4507f746fad56a30da47a3b9307001"


def marker(name: str) -> bytes:
    return f"@@{name}@@".encode("ascii")


def validate(source: bytes) -> None:
    blocks = re.findall(rb'<script id="data" type="application/json">(.*?)</script>', source, re.S)
    if len(blocks) != 1 or sha256(blocks[0]).hexdigest() != DATA_HASH:
        raise ValueError("Unexpected aggregate payload")
    if any(key in source for key in (b"<iframe", b'id="archive"', b"scoreProfile", b"LAB.frequency")):
        raise ValueError("Unexpected embedded profile engine")
    source.decode("utf-8")


def split(source: bytes, dest: Path) -> None:
    validate(source)
    parts = {}
    for name, (start, end) in BLOCKS.items():
        if source.count(start) != 1 or marker(name) in source:
            raise ValueError(f"Unexpected boundary for {name}")
        left = source.index(start) + start.index(b">") + 1
        right = source.index(end, left)
        parts[name] = source[left:right]
        source = source[:left] + marker(name) + source[right:]
    dest.mkdir(parents=True, exist_ok=False)
    for name, content in {"page.html": source, **parts}.items():
        (dest / name).write_bytes(content)


def assemble(directory: Path) -> bytes:
    source = (directory / "page.html").read_bytes()
    for name in BLOCKS:
        if source.count(marker(name)) != 1:
            raise ValueError(f"Missing or duplicate placeholder for {name}")
        source = source.replace(marker(name), (directory / name).read_bytes())
    validate(source)
    return source


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    split_command = commands.add_parser("unpack")
    split_command.add_argument("language", choices=["it", "en"])
    split_command.add_argument("dest", type=Path)
    build_command = commands.add_parser("build")
    build_command.add_argument("directory", type=Path)
    build_command.add_argument("output", type=Path)
    commands.add_parser("check")
    args = parser.parse_args()
    if args.action == "build":
        html = assemble(args.directory)
        with args.output.open("xb") as target:
            target.write(html)
        return
    if args.action == "unpack":
        split((ROOT / "docs" / args.language / "index.html").read_bytes(), args.dest)
        return
    with TemporaryDirectory() as work:
        for language in ("it", "en"):
            raw = (ROOT / "docs" / language / "index.html").read_bytes()
            folder = Path(work) / language
            split(raw, folder)
            if raw != assemble(folder):
                raise ValueError(f"Byte mismatch for {language}")
            print(language, sha256(raw).hexdigest())


if __name__ == "__main__":
    main()
