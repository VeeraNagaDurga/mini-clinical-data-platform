from datetime import date
import duckdb
import pipeline
import privacy

def test_no_real_ids_or_birth_dates(tmp_path):
    files = {
        "patients": "Id,BIRTHDATE,FIRST\nreal-id-1,1970-03-04,Zelda\n",
        "conditions": "PATIENT,CODE,START,STOP\nreal-id-1,44054006,2010-01-01,\n",
        "medications": "PATIENT,CODE,DESCRIPTION,START,STOP\nreal-id-1,1,Metformin 500 MG,2020-01-01,\n",
        "observations": "PATIENT,CODE,DATE,VALUE,UNITS\nreal-id-1,4548-4,2020-02-01,7,%\n",
    }
    for name, text in files.items():
        (tmp_path / f"{name}.csv").write_text(text)
    con = duckdb.connect()
    pipeline.load(con, tmp_path)
    pipeline.clean(con)
    out = tmp_path / "research.duckdb"
    assert privacy.build(con, out, b"test-key") == 1

    safe = duckdb.connect(str(out), read_only=True)
    for table in ["patients", "conditions", "medications", "observations"]:
        text = str(safe.execute(f"SELECT * FROM {table}").fetchall())
        assert "real-id-1" not in text and "Zelda" not in text
    assert safe.execute("SELECT adult_on FROM patients").fetchone()[0] != date(1988, 3, 4)
    assert safe.execute("SELECT start_date FROM medications").fetchone()[0] != date(2020, 1, 1)
