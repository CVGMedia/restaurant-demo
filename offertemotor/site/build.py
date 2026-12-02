"""Fill in your details and build the website for publishing.

1. Open details.json in Notepad and fill in every value. Examples:
     "TELEFOON": "+32 470 12 34 56"        (how it is shown)
     "TELEFOON_LINK": "+32470123456"       (same number, no spaces: used for tap-to-call)
     "WHATSAPP_NUMMER": "32470123456"      (country code, no + and no spaces)
     "DATUM": "2 december 2026"
2. Run:  python build.py
3. Upload the folder  dist  to Netlify (see README.md).

The build stops if a value is still empty, so the live site never shows [[PLACEHOLDERS]].
"""
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
COPY = ["styles.css", "favicon.svg", "robots.txt", "sitemap.xml", "netlify.toml", "fonts"]
PAGES = ["index.html", "privacy.html", "bedankt.html"]


def main() -> None:
    details = json.loads((HERE / "details.json").read_text(encoding="utf-8"))
    missing = [k for k, v in details.items() if not str(v).strip()]
    if missing:
        sys.exit("Fill these in details.json first: " + ", ".join(missing))
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for name in COPY:
        src = HERE / name
        if src.is_dir():
            shutil.copytree(src, DIST / name)
        else:
            shutil.copy2(src, DIST / name)
    for page in PAGES:
        text = (HERE / page).read_text(encoding="utf-8")
        for key, value in details.items():
            text = text.replace(f"[[{key}]]", str(value).strip())
        left = sorted(set(re.findall(r"\[\[[A-Z_]+\]\]", text)))
        if left:
            sys.exit(f"{page} still has unknown placeholders: {', '.join(left)}")
        (DIST / page).write_text(text, encoding="utf-8")
    print(f"Done. Upload the folder {DIST} to Netlify.")


if __name__ == "__main__":
    main()
