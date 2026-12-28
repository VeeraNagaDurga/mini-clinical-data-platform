"""Save row counts per file and per cleaning rule. Counts only, no patient data."""
import json
from pathlib import Path

def save(con, read, path):
    files = []
    for table, total in read.items():
        kept = con.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
        files.append({"file": f"{table}.csv", "read": total, "kept": kept, "removed": total - kept})
    rules = con.execute("SELECT file, rule, action, count(*) FROM audit GROUP BY ALL ORDER BY ALL").fetchall()
    Path(path).write_text(json.dumps({
        "files": files,
        "rules": [{"file": f, "rule": r, "action": a, "rows": n} for f, r, a, n in rules],
    }))
