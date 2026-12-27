"""Load the four CSVs into DuckDB, clean them, and log every removed or changed row."""
from pathlib import Path

# Only these columns are stored, so names and addresses never enter the clean database.
COLUMNS = {
    "patients": ["Id", "BIRTHDATE"],
    "conditions": ["PATIENT", "CODE", "START", "STOP"],
    "medications": ["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"],
    "observations": ["PATIENT", "CODE", "DATE", "VALUE", "UNITS"],
}

def day(col):
    """SQL: calendar date as written (no timezone conversion), NULL if invalid."""
    return (f"CASE WHEN regexp_matches({col}, '^\\d{{4}}-\\d{{2}}-\\d{{2}}($|[T ])') "
            f"THEN TRY_CAST(substr({col}, 1, 10) AS DATE) END")

def log(con, table, rule, action, where):
    con.execute(f"INSERT INTO audit SELECT '{table}', rn, '{rule}', '{action}' FROM {table} WHERE {where}")

def reject(con, table, rule, where):
    log(con, table, rule, "removed", where)
    con.execute(f"DELETE FROM {table} WHERE {where}")

def load(con, folder):
    con.execute("CREATE TABLE audit(file VARCHAR, row_number BIGINT, rule VARCHAR, action VARCHAR)")
    read = {}
    for table, cols in COLUMNS.items():
        path = str(Path(folder) / f"{table}.csv").replace("'", "''")
        con.execute(f"CREATE TEMP TABLE raw AS SELECT row_number() OVER () AS rn, * "
                    f"FROM read_csv('{path}', all_varchar=true, header=true)")
        read[table] = con.execute("SELECT count(*) FROM raw").fetchone()[0]
        # A duplicate means EVERY original column matches, not just the stored ones.
        names = [r[0] for r in con.execute("DESCRIBE raw").fetchall() if r[0] != "rn"]
        every = ", ".join(f'"{n}"' for n in names)
        con.execute(f"CREATE TABLE {table} AS SELECT rn, {', '.join(cols)}, "
                    f"row_number() OVER (PARTITION BY {every} ORDER BY rn) AS copy FROM raw")
        con.execute("DROP TABLE raw")
        reject(con, table, "exact duplicate row", "copy > 1")
    return read

def clean(con):
    reject(con, "patients", "blank patient id", "Id IS NULL")
    reject(con, "patients", "blank or invalid birth date", f"({day('BIRTHDATE')}) IS NULL")
    reject(con, "patients", "repeated id (first row kept)",
           "rn NOT IN (SELECT min(rn) FROM patients GROUP BY Id)")
    con.execute("ALTER TABLE patients ALTER BIRTHDATE TYPE DATE USING TRY_CAST(substr(BIRTHDATE,1,10) AS DATE)")

    for table, date_col in [("conditions", "START"), ("medications", "START"), ("observations", "DATE")]:
        reject(con, table, "unknown or blank patient",
               "PATIENT IS NULL OR PATIENT NOT IN (SELECT Id FROM patients)")
        reject(con, table, "blank code", "CODE IS NULL")
        reject(con, table, "blank or invalid date", f"({day(date_col)}) IS NULL")
        reject(con, table, "date before birth or in the future",
               f"({day(date_col)}) < (SELECT BIRTHDATE FROM patients p WHERE p.Id = {table}.PATIENT) "
               f"OR ({day(date_col)}) > current_date")

    for table in ["conditions", "medications"]:
        bad = f"STOP IS NOT NULL AND (({day('STOP')}) IS NULL OR ({day('STOP')}) < ({day('START')}))"
        log(con, table, "invalid STOP cleared", "changed", bad)
        con.execute(f"UPDATE {table} SET STOP = NULL WHERE {bad}")
        for col in ["START", "STOP"]:
            con.execute(f"ALTER TABLE {table} ALTER {col} TYPE DATE USING TRY_CAST(substr({col},1,10) AS DATE)")
    con.execute("ALTER TABLE observations ALTER DATE TYPE DATE USING TRY_CAST(substr(DATE,1,10) AS DATE)")

    reject(con, "observations", "blank value", "VALUE IS NULL")
    # HbA1c in mmol/mol is converted with the NGSP/IFCC master equation.
    mmol = "CODE = '4548-4' AND UNITS = 'mmol/mol' AND TRY_CAST(VALUE AS DOUBLE) IS NOT NULL"
    log(con, "observations", "HbA1c mmol/mol converted to %", "changed", mmol)
    con.execute(f"UPDATE observations SET VALUE = CAST(round(0.09148*CAST(VALUE AS DOUBLE)+2.152, 2) AS VARCHAR), "
                f"UNITS = '%' WHERE {mmol}")
    reject(con, "observations", "HbA1c not numeric, wrong unit or impossible",
           "CODE = '4548-4' AND (UNITS IS DISTINCT FROM '%' OR TRY_CAST(VALUE AS DOUBLE) IS NULL "
           "OR NOT TRY_CAST(VALUE AS DOUBLE) BETWEEN 2 AND 25)")
        # Unit fixes found by inspecting the real data. Each one is logged.
    fixes = [
        ("enzyme [iU]/L relabelled U/L",
         "CODE IN ('1742-6','1920-8','6768-6') AND UNITS = '[iU]/L'", "UNITS = 'U/L'"),
        ("globulin mislabelled g/L relabelled g/dL",
         "CODE = '10834-0' AND UNITS = 'g/L' AND TRY_CAST(VALUE AS DOUBLE) < 10", "UNITS = 'g/dL'"),
        ("eGFR without body-size adjustment kept as a separate test",
         "CODE = '33914-3' AND UNITS = 'mL/min'", "CODE = '33914-3:unadjusted'"),
    ]
    for rule, where, change in fixes:
        log(con, "observations", rule, "changed", where)
        con.execute(f"UPDATE observations SET {change} WHERE {where}")
    # One unit per lab: keep the most common one, quarantine the rest.
    con.execute("CREATE TEMP TABLE main_unit AS SELECT CODE, mode(UNITS) AS unit FROM observations GROUP BY CODE")
    reject(con, "observations", "minority unit for this lab",
           "UNITS IS DISTINCT FROM (SELECT unit FROM main_unit m WHERE m.CODE = observations.CODE)")

    # Heuristic generic name: drop brand, strength and dose-form words.
    con.execute(r"""ALTER TABLE medications ADD COLUMN generic VARCHAR;
        UPDATE medications SET generic = trim(regexp_replace(regexp_replace(lower(coalesce(DESCRIPTION,'')),
          '\[[^\]]*\]|\b\d+(\.\d+)?\s*(hr|mg/ml|mg|mcg|ml|unt/ml|unt|actuat)?\b|\b(oral|tablet|capsule|extended|release|injection|solution|suspension)\b', '', 'g'),
          '\s+', ' ', 'g'))""")

def research_answer(con):
    return con.execute("""
    WITH first_met AS (SELECT PATIENT, min(START) AS d FROM medications
                       WHERE lower(DESCRIPTION) LIKE '%metformin%' GROUP BY PATIENT)
    SELECT count(*) FROM first_met f JOIN patients p ON p.Id = f.PATIENT
    WHERE year(f.d) - year(p.BIRTHDATE)
          - CASE WHEN strftime(f.d,'%m%d') < strftime(p.BIRTHDATE,'%m%d') THEN 1 ELSE 0 END >= 18
      AND EXISTS (SELECT 1 FROM conditions c WHERE c.PATIENT = p.Id AND c.CODE = '44054006')
      AND EXISTS (SELECT 1 FROM observations o WHERE o.PATIENT = p.Id AND o.CODE = '4548-4'
                  AND o.DATE > f.d AND CAST(o.VALUE AS DOUBLE) > 5.7)
    """).fetchone()[0]
