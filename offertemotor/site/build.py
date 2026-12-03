"""Fill in your details and build the website for publishing.

1. Open details.json in Notepad and fill in every value. Examples:
     "TELEFOON": "+32 470 12 34 56"        (how it is shown)
     "TELEFOON_LINK": "+32470123456"       (same number, no spaces: used for tap-to-call)
     "WHATSAPP_NUMMER": "32470123456"      (country code, no + and no spaces)
     "DATUM": "2 december 2026"
2. Run:  python build.py
3. Upload the file  offertemotor-site.zip  to Netlify: Drop new files, then Publish (see README.md).

The build stops if a value is still empty, so the live site never shows [[PLACEHOLDERS]].
"""
import html
import json
import re
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
DIST = HERE / "dist"
ZIP = HERE / "offertemotor-site.zip"
COPY = ["styles.css", "favicon.svg", "robots.txt", "sitemap.xml", "netlify.toml", "fonts"]
PAGES = ["index.html", "privacy.html", "bedankt.html"]


def check_formats(d: dict) -> list[str]:
    problems = []
    if "@" not in d.get("EMAIL", "") or " " in d.get("EMAIL", "").strip():
        problems.append("EMAIL must be one email address, e.g. naam@domein.be")
    if not re.fullmatch(r"\+\d{8,15}", d.get("TELEFOON_LINK", "").strip()):
        problems.append('TELEFOON_LINK: + and digits only, no spaces, e.g. "+32470123456"')
    if not re.fullmatch(r"\d{8,15}", d.get("WHATSAPP_NUMMER", "").strip()):
        problems.append('WHATSAPP_NUMMER: digits only, no + and no spaces, e.g. "32470123456"')
    return problems


def main() -> None:
    try:
        # utf-8-sig: Notepad sometimes saves with an invisible BOM marker at the start
        details = json.loads((HERE / "details.json").read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as e:
        sys.exit(f"details.json is not valid (line {e.lineno}): check the quotes and commas. {e.msg}")
    missing = [k for k, v in details.items() if not str(v).strip()]
    if missing:
        sys.exit("Fill these in details.json first: " + ", ".join(missing))
    problems = check_formats(details)
    if problems:
        sys.exit("Please fix in details.json:\n- " + "\n- ".join(problems))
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
            text = text.replace(f"[[{key}]]", html.escape(str(value).strip()))
        left = sorted(set(re.findall(r"\[\[[A-Z_]+\]\]", text)))
        if left:
            sys.exit(f"{page} still has unknown placeholders: {', '.join(left)}")
        (DIST / page).write_text(text, encoding="utf-8")
    # Zip with forward slashes inside (Windows PowerShell 5.1 writes backslashes, which Netlify rejects).
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(DIST.rglob("*")):
            if f.is_file():
                z.write(f, f.relative_to(DIST).as_posix())
    print(f"Done. Upload this file to Netlify (Drop new files): {ZIP}")


if __name__ == "__main__":
    main()
