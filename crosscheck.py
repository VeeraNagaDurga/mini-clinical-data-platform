"""Second calculation of the research answer: plain Python on the raw CSVs, no DuckDB."""
import csv
from datetime import date
from pathlib import Path

def rows(folder, name):
    with open(Path(folder) / f"{name}.csv", newline="", encoding="utf-8") as f:
        yield from csv.DictReader(f)

def day(text):
    try:
        if len(text) > 10 and text[10] not in "T ":
            return None
        return date.fromisoformat(text[:10]) if len(text) >= 10 else None
    except ValueError:
        return None

def answer(folder):
    born = {}
    for r in rows(folder, "patients"):
        if r["Id"] and day(r["BIRTHDATE"]):
            born.setdefault(r["Id"], day(r["BIRTHDATE"]))

    def valid(pid, d):
        return pid in born and d is not None and born[pid] <= d <= date.today()

    first = {}
    for r in rows(folder, "medications"):
        pid, d = r["PATIENT"], day(r["START"])
        if r["CODE"] and "metformin" in r["DESCRIPTION"].lower() and valid(pid, d):
            first[pid] = min(d, first.get(pid, d))

    diabetic = {r["PATIENT"] for r in rows(folder, "conditions")
                if r["CODE"] == "44054006" and valid(r["PATIENT"], day(r["START"]))}

    high = set()
    for r in rows(folder, "observations"):
        pid, d = r["PATIENT"], day(r["DATE"])
        if r["CODE"] != "4548-4" or pid not in first or not valid(pid, d) or d <= first[pid]:
            continue
        try:
            v = float(r["VALUE"])
        except ValueError:
            continue
        if r["UNITS"] == "mmol/mol":
            v = round(0.09148 * v + 2.152, 2)
        elif r["UNITS"] != "%":
            continue
        if 5.7 < v <= 25:
            high.add(pid)

    def age(pid):
        b, m = born[pid], first[pid]
        return m.year - b.year - ((m.month, m.day) < (b.month, b.day))

    return sum(1 for p in high if p in diabetic and age(p) >= 18)
