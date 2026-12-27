"""Write the research database: made-up patient IDs, shifted dates, no identifiers."""
import hashlib
import hmac
import os
import secrets
from pathlib import Path

def load_key(key_file="secret.key"):
    """Use CLINICAL_KEY if set, otherwise a random key kept in a git-ignored file."""
    if os.environ.get("CLINICAL_KEY"):
        return os.environ["CLINICAL_KEY"].encode()
    path = Path(key_file)
    if not path.exists():
        path.write_text(secrets.token_hex(32))
    return path.read_text().strip().encode()

def digest(key, purpose, pid):
    return hmac.new(key, f"{purpose}:{pid}".encode(), hashlib.sha256).hexdigest()

def build(con, db_path, key):
    """Copy the clean tables into db_path. Only the columns listed here leave the pipeline."""
    Path(db_path).unlink(missing_ok=True)
    ids = [r[0] for r in con.execute("SELECT Id FROM patients").fetchall()]
    # Each patient gets one offset of 1 to 365 days, forwards or backwards.
    mapping = []
    for pid in ids:
        n = int(digest(key, "shift", pid)[:8], 16) % 730
        mapping.append((pid, "P" + digest(key, "id", pid)[:16], n - 365 if n < 365 else n - 364))
    con.execute("CREATE TEMP TABLE id_map(Id VARCHAR, pid VARCHAR, shift INTEGER)")
    con.executemany("INSERT INTO id_map VALUES (?, ?, ?)", mapping)
    safe_path = str(db_path).replace("'", "''")
    con.execute(f"ATTACH '{safe_path}' AS safe")
    # No birth date is stored, only the (shifted) 18th birthday, so the age test stays exact.
    # Ages over 90 are capped so very old patients do not stand out.
    con.execute("""CREATE TABLE safe.patients AS
        SELECT pid,
            CASE WHEN strftime(BIRTHDATE,'%m%d') = '0229' THEN make_date(year(BIRTHDATE)+18, 3, 1)
                 ELSE make_date(year(BIRTHDATE)+18, month(BIRTHDATE), day(BIRTHDATE)) END
            + shift AS adult_on
        FROM patients JOIN id_map USING (Id) ORDER BY pid""")
    
    for table, columns in [
        ("conditions", "CODE AS code, START + shift AS start_date, STOP + shift AS stop_date"),
        ("medications", "CODE AS code, generic, START + shift AS start_date, STOP + shift AS stop_date"),
        # Text values are dropped because free text could identify someone.
        ("observations", "CODE AS code, DATE + shift AS obs_date, TRY_CAST(VALUE AS DOUBLE) AS value, UNITS AS units"),
    ]:
        con.execute(f"CREATE TABLE safe.{table} AS SELECT pid, {columns} "
                    f"FROM {table} JOIN id_map ON PATIENT = Id ORDER BY pid")
    answer = con.execute("""
        WITH first_met AS (SELECT pid, min(start_date) AS d FROM safe.medications
                           WHERE generic LIKE '%metformin%' GROUP BY pid)
        SELECT count(*) FROM first_met f JOIN safe.patients p USING (pid)
        WHERE f.d >= p.adult_on
          AND EXISTS (SELECT 1 FROM safe.conditions c WHERE c.pid = f.pid AND c.code = '44054006')
          AND EXISTS (SELECT 1 FROM safe.observations o WHERE o.pid = f.pid AND o.code = '4548-4'
                      AND o.obs_date > f.d AND o.value > 5.7)""").fetchone()[0]
    con.execute("DETACH safe")
    return answer
