"""Usage: python run.py --data <folder>"""
import argparse
from pathlib import Path
import duckdb
import crosscheck
import pipeline

def run(folder, out="output"):
    Path(out).mkdir(exist_ok=True)
    db = Path(out) / "clean.duckdb"
    db.unlink(missing_ok=True)
    con = duckdb.connect(str(db))
    read = pipeline.load(con, folder)
    pipeline.clean(con)
    for table, total in read.items():
        kept = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        removed = con.execute("SELECT count(*) FROM audit WHERE file=? AND action='removed'", [table]).fetchone()[0]
        assert total == kept + removed, f"{table}: rows do not add up"
        print(f"{table}: read {total}, kept {kept}, removed {removed}")
    for row in con.execute("SELECT file, rule, action, count(*) FROM audit GROUP BY ALL ORDER BY ALL").fetchall():
        print("  ", *row)
    con.execute(f"COPY audit TO '{Path(out) / 'audit.csv'}' (HEADER)")
    first, second = pipeline.research_answer(con), crosscheck.answer(folder)
    con.close()
    if first != second:
        raise SystemExit("FAILED: the two calculations disagree")
    # Counts under 10 are never shown.
    print("Research answer:", first if first >= 10 else "suppressed (under 10)")
    return first

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    run(ap.parse_args().data)
