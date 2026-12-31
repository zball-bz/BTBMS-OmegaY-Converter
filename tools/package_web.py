#!/usr/bin/env python3
"""Package the Emscripten build as a relative static site and a standalone HTML page."""

import argparse
import base64
import hashlib
from pathlib import Path
import shutil
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "web"


def b64(data):
    return base64.b64encode(data).decode("ascii")


def replace_once(text, key, value):
    if text.count(key) != (2 if key == "./mark.svg" else 1):
        raise ValueError(f"Unexpected template: {key}")
    return text.replace(key, value)


def single_html(files, html, standalone):
    # A classic worker works on file:// even with the network disabled.
    logic = replace_once(files["worker.mjs"].decode(), 'import createOrdinal from "./engine.mjs";', "")
    worker = standalone + "\n;(async () => {\n" + logic + "\n})();\n"
    css = replace_once(
        files["style.css"].decode(),
        "./fonts/plex-mono-400.woff2",
        "data:font/woff2;base64," + b64(files["fonts/plex-mono-400.woff2"]),
    )
    license_text = files["fonts/IBM-Plex-OFL.txt"].decode()
    css = "/*\n" + license_text.replace("*/", "* /") + "\n*/\n" + css
    s = replace_once(html, "./mark.svg", "data:image/svg+xml;base64," + b64(files["mark.svg"]))
    s = replace_once(s, '<link rel="stylesheet" href="./style.css">', "<style>" + css + "</style>")
    s = replace_once(s, '<script src="./mountain.js" defer></script>', "")
    js = files["mountain.js"].decode() + "\n" + files["app.js"].decode()
    if "</script" in (worker + js).lower():
        raise ValueError("Unexpected closing script tag in sources")
    return replace_once(
        s,
        '<script src="./app.js" defer></script>',
        '<script type="text/plain" id="embedded-worker">\n'
        + worker
        + "</script>\n  <script>\n"
        + js
        + "\n</script>",
    )


def archive(path, directory):
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as target:
        for f in sorted(directory.rglob("*")):
            if not f.is_file():
                continue
            info = zipfile.ZipInfo(f.relative_to(directory).as_posix(), (2026, 12, 31, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            target.writestr(info, f.read_bytes())
    with zipfile.ZipFile(path) as src:
        assert "index.html" in src.namelist() and src.testzip() is None


def build(engine, dist):
    files = {
        name: (SRC / name).read_bytes()
        for name in (
            "app.js",
            "mountain.js",
            "worker.mjs",
            "style.css",
            "mark.svg",
            "fonts/plex-mono-400.woff2",
            "fonts/IBM-Plex-OFL.txt",
        )
    }
    for name in ("engine.mjs", "engine.wasm"):
        files[name] = (engine / name).read_bytes()
    if not files["engine.wasm"].startswith(b"\x00asm"):
        raise ValueError("Not a WebAssembly module")
    version = hashlib.sha256(b"".join(files.values())).hexdigest()[:12]
    html = (SRC / "index.html").read_text(encoding="utf-8")
    assets = "assets/" + version
    hosted = html
    for filename in ("style.css", "app.js", "mountain.js", "mark.svg"):
        hosted = replace_once(hosted, "./" + filename, "./" + assets + "/" + filename)
    single = single_html(files, html, (engine / "engine_offline.js").read_text(encoding="utf-8"))
    dist.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dist) as temp:
        tree = Path(temp) / "site"
        for name, data in files.items():
            file = tree / assets / name
            file.parent.mkdir(exist_ok=True, parents=True)
            file.write_bytes(data)
        (tree / "index.html").write_text(hosted, encoding="utf-8")
        path = dist / "BTBMS-OmegaY-web.zip"
        archive(path, tree)
        page = dist / "BTBMS-OmegaY-offline.html"
        page.write_text(single, encoding="utf-8")
        # Only replace an existing generated site, never a user's web root.
        destination = dist / "site"
        if destination.exists():
            if not (destination / "index.html").is_file() or not list(
                destination.glob("assets/*/engine.wasm")
            ):
                raise ValueError(f"Refusing to replace unrelated directory {destination}")
            shutil.rmtree(destination)
        tree.rename(destination)
    for f in (path, page):
        print(f"{f}   {f.stat().st_size:,} bytes")
    print(f"Static site: {destination}  ({assets})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", type=Path, default=ROOT / "build" / "wasm")
    parser.add_argument("--dist", type=Path, default=ROOT / "dist")
    options = parser.parse_args()
    build(options.engine, options.dist)
