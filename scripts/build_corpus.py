"""Build a reproducible aerospace corpus from Wikipedia (CC BY-SA 4.0).

Downloads plain-text extracts for a curated list of aerospace topics and saves them
as markdown files under ``corpus/``. Wikipedia text is licensed CC BY-SA 4.0; each
file keeps a source/attribution header.

Usage:  python scripts/build_corpus.py
"""

from __future__ import annotations

import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

CORPUS_DIR = Path(__file__).resolve().parent.parent / "corpus"

# Curated, Skyroot-relevant aerospace topics.
TOPICS = [
    "Rocket engine",
    "Rocket propellant",
    "Specific impulse",
    "De Laval nozzle",
    "Multistage rocket",
    "Solid-propellant rocket",
    "Liquid-propellant rocket",
    "Combustion",
    "Orbital mechanics",
    "Launch vehicle",
    "Reynolds number",
    "Computational fluid dynamics",
    "Turbofan",
    "Thrust",
    "Tsiolkovsky rocket equation",
    "Nozzle",
]

API = "https://en.wikipedia.org/w/api.php"


def fetch_extract(title: str) -> str:
    params = {
        "action": "query",
        "prop": "extracts",
        "explaintext": "1",
        "redirects": "1",
        "format": "json",
        "titles": title,
    }
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "aero-rag-corpus/0.1"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    return page.get("extract", "")


def slugify(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", title.lower()).strip("_")


def main() -> int:
    CORPUS_DIR.mkdir(parents=True, exist_ok=True)
    written = 0
    for title in TOPICS:
        try:
            text = fetch_extract(title)
        except Exception as exc:  # network issues shouldn't abort the whole run
            print(f"  ! {title}: {exc}")
            continue
        if not text or len(text) < 500:
            print(f"  ! {title}: extract too short, skipping")
            continue
        slug = slugify(title)
        header = (
            f"# {title}\n\n"
            f"> Source: Wikipedia, \"{title}\" (https://en.wikipedia.org/wiki/"
            f"{urllib.parse.quote(title.replace(' ', '_'))}). Licensed CC BY-SA 4.0.\n\n"
        )
        (CORPUS_DIR / f"{slug}.md").write_text(header + text, encoding="utf-8")
        written += 1
        print(f"  + {title} -> {slug}.md ({len(text):,} chars)")
    print(f"Done. {written}/{len(TOPICS)} documents written to {CORPUS_DIR}")
    return 0 if written else 1


if __name__ == "__main__":
    sys.exit(main())
