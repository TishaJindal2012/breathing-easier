"""Copy every results table out of the executed notebooks into data/notebook_tables.json.

The app reads that file, so no result is typed by hand. Needs only the standard library.
Run from the repository root:  python tools/extract_results.py
"""
import json
import re
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# key in the app -> (notebook number, cell number, which table in that cell)
WANTED = {
    "missing_by_year": (1, 13, 0), "cleaning_log": (2, 5, 0), "aqi_categories": (2, 13, 0), "missing_before_after": (2, 15, 0),
    "city_summary": (3, 3, 0), "kruskal": (3, 9, 0), "city_pairs": (3, 10, 0), "weather_effect": (3, 19, 0),
    "lockdown": (3, 22, 0), "diwali": (3, 26, 0), "evening_test": (4, 12, 0), "profiles": (5, 4, 0), "profile_counts": (5, 5, 0),
}


class Table(HTMLParser):
    def __init__(self):
        super().__init__(); self.rows, self.cell = [], None

    def handle_starttag(self, tag, attrs):
        if tag == "tr": self.rows.append([])
        if tag in ("td", "th"): self.cell = ""

    def handle_data(self, data):
        if self.cell is not None: self.cell += data

    def handle_endtag(self, tag):
        if tag in ("td", "th"): self.rows[-1].append(self.cell.strip()); self.cell = None


def number(x):
    try: return float(x.replace(",", ""))
    except ValueError: return x


def main():
    books = {int(p.name[0]): json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "notebooks").glob("[1-5]_*.ipynb")}
    out = {}
    for key, (nb, cell, k) in WANTED.items():
        html = ["".join(o["data"]["text/html"]) for o in books[nb]["cells"][cell].get("outputs", []) if "text/html" in o.get("data", {})]
        t = Table(); t.feed(html[k]); rows = t.rows
        head, body = rows[0], rows[1:]
        if body and all(c == "" for c in body[0][1:]) and body[0][0]: body = body[1:]      # row that only names the index
        out[key] = {"source": f"Notebook {nb}, cell {cell}", "columns": head, "rows": [[number(c) for c in r] for r in body]}
    log = lambda nb, cell: "".join("".join(o.get("text", "")) for o in books[nb]["cells"][cell].get("outputs", []))
    out["validation_log"] = {"regression": log(4, 9), "classification": log(4, 17), "clusters": log(5, 3), "stability": log(5, 4), "split": log(4, 5)}
    (ROOT / "data" / "notebook_tables.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("Saved", len(out), "items")


if __name__ == "__main__":
    main()
