"""Usage: python run.py --data <folder>"""
import argparse
from pathlib import Path
import duckdb
import crosscheck
import pipeline
import privacy
import quality

def run(folder, out="output"):
    Path(out).mkdir(exist_ok=True)
    # The cleaned data still has real IDs, so it stays in memory and is never saved.
    (Path(out) / "clean.duckdb").unlink(missing_ok=True)
    con = duckdb.connect()
    read = pipeline.load(con, folder)
    pipeline.clean(con)
    for table, total in read.items():
        kept = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        removed = con.execute("SELECT count(*) FROM audit WHERE file=? AND action='removed'", [table]).fetchone()[0]
        assert total == kept + removed, f"{table}: rows do not add up"
        print(f"{table}: read {total}, kept {kept}, removed {removed}")
    for table, cols in pipeline.COLUMNS.items():
        for col in cols:
            blanks = con.execute(f"SELECT count(*) FROM {table} WHERE {col} IS NULL").fetchone()[0]
            if blanks:
                print(f"   blank values kept in {table}.{col}: {blanks}")
    for row in con.execute("SELECT file, rule, action, count(*) FROM audit GROUP BY ALL ORDER BY ALL").fetchall():
        print("  ", *row)
    quality.save(con, read, Path(out) / "quality.json")
    con.execute(f"COPY audit TO '{Path(out) / 'audit.csv'}' (HEADER)")
    first, second = pipeline.research_answer(con), crosscheck.answer(folder)
    shifted = privacy.build(con, Path(out) / "research.duckdb", privacy.load_key())
    con.close()
    if not first == second == shifted:
        raise SystemExit("FAILED: the calculations disagree")
    print("Privacy check: answer unchanged after new IDs and date shifting")
    # Counts under 10 are never shown.
    print("Research answer:", first if first >= 10 else "suppressed (under 10)")
    return first

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True)
    run(ap.parse_args().data)
