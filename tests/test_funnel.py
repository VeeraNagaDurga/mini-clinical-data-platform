import duckdb
from queries import CountService

def test_funnel_withholds_small_drop(tmp_path):
    """40 have diabetes, 38 took metformin: showing both would expose 2 people."""
    path = tmp_path / "f.duckdb"
    con = duckdb.connect(str(path))
    con.execute("""
        CREATE TABLE patients AS SELECT i AS pid, DATE '2000-01-01' AS adult_on FROM range(100) t(i);
        CREATE TABLE conditions AS SELECT i AS pid, '44054006' AS code FROM range(40) t(i);
        CREATE TABLE medications AS SELECT i AS pid, 'metformin' AS generic, DATE '2020-01-01' AS start_date FROM range(38) t(i);
        CREATE TABLE observations AS SELECT i AS pid, '4548-4' AS code, DATE '2021-01-01' AS obs_date, 7.0 AS value FROM range(20) t(i);
    """)
    con.close()
    counts = [s["patients"] for s in CountService(path).funnel()]
    assert counts[3] == 20 and counts[0] == 40 and counts[1] is None and counts[2] is None
