"""Break our own pipeline with synthetic bad data. Usage: python demo.py"""
import tempfile
from pathlib import Path
import duckdb
import pipeline
from queries import CountService, Refused

def bad_inputs(folder):
    files = {
        "patients": "Id,BIRTHDATE\na,1970-01-01\n",
        "conditions": "PATIENT,CODE,START,STOP\nghost,44054006,2010-01-01,\n",
        "medications": "PATIENT,CODE,DESCRIPTION,START,STOP\na,1,Metformin,2021-02-30,\n",
        "observations": "PATIENT,CODE,DATE,VALUE,UNITS\na,4548-4,2020-01-01,8,mg/dL\n",
    }
    for name, text in files.items():
        (folder / f"{name}.csv").write_text(text)
    con = duckdb.connect()
    pipeline.load(con, folder)
    pipeline.clean(con)
    print("Bad inputs (unknown patient, impossible date, wrong unit):")
    for row in con.execute("SELECT file, rule, action FROM audit ORDER BY file").fetchall():
        print("  ", *row)

def service_for(folder, groups):
    """Build a tiny research database: groups maps diagnosis code to patient numbers."""
    path = folder / "attack.duckdb"
    con = duckdb.connect(str(path))
    con.execute("CREATE TABLE patients AS SELECT CAST(i AS VARCHAR) AS pid FROM range(100) t(i)")
    con.execute("CREATE TABLE conditions(pid VARCHAR, code VARCHAR)")
    for code, members in groups.items():
        con.executemany("INSERT INTO conditions VALUES (?, ?)", [(str(i), code) for i in members])
    con.close()
    return CountService(path)

def ask(service, code):
    try:
        return service.diagnosis(code)
    except Refused as reason:
        return str(reason)

def attacks(folder):
    s = service_for(folder, {"1111": range(20), "2222": range(21), "3333": range(20, 40),
                             "4444": range(41), "5555": [1]})
    print("Single-patient query:", ask(s, "5555"))
    print("Subtraction attack:", ask(s, "1111"), "then", ask(s, "2222"))
    # Honest limit: three groups, each pair differs by 10+, but together they isolate one.
    b, c = ask(s, "3333"), ask(s, "4444")
    print("Three-query attack GETS THROUGH:", c, "-", ask(s, "1111"), "-", b, "= 1 patient")

if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        bad_inputs(Path(tmp))
        attacks(Path(tmp))
