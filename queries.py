"""Count-only queries over the research database, with small-count and differencing guards."""
import math
import re
import threading
import duckdb

MIN_COUNT = 10

class Refused(Exception):
    pass

RESEARCH = """
WITH first_met AS (SELECT pid, min(start_date) AS d FROM medications
                   WHERE generic LIKE '%metformin%' GROUP BY pid)
SELECT f.pid FROM first_met f JOIN patients p USING (pid)
WHERE f.d >= p.adult_on
  AND EXISTS (SELECT 1 FROM conditions c WHERE c.pid = f.pid AND c.code = '44054006')
  AND EXISTS (SELECT 1 FROM observations o WHERE o.pid = f.pid AND o.code = '4548-4'
              AND o.obs_date > f.d AND o.value > 5.7)"""

def check(pattern, text):
    if not re.fullmatch(pattern, text):
        raise Refused("invalid input")
    return text

class CountService:
    def __init__(self, db_path):
        self.con = duckdb.connect(str(db_path), read_only=True)
        patients = frozenset(r[0] for r in self.con.execute("SELECT pid FROM patients").fetchall())
        self.total = len(patients)
        self.partitions = [patients]
        self.lock = threading.Lock()

    def release(self, sql, params=()):
        # cursor() gives each request its own connection, which is safe with threads.
        found = frozenset(r[0] for r in self.con.cursor().execute(sql, list(params)).fetchall())
        n = len(found)
        # One message for every refusal reason, so the refusal itself says less.
        refusal = Refused("refused to protect patient privacy")
        if n < MIN_COUNT or 0 < self.total - n < MIN_COUNT:
            raise refusal
        with self.lock:
            refined = []
            for group in self.partitions:
                included, excluded = group & found, group - found
                if ((included and len(included) < MIN_COUNT)
                        or (excluded and len(excluded) < MIN_COUNT)):
                    raise refusal
                if included:
                    refined.append(included)
                if excluded:
                    refined.append(excluded)
            self.partitions = refined
        return n

    def diagnosis(self, code):
        return self.release("SELECT DISTINCT pid FROM conditions WHERE code = ?",
                            [check(r"\d{4,18}", code)])

    def drug(self, name):
        name = check(r"[a-z]{4,40}", name.lower())
        return self.release("SELECT DISTINCT pid FROM medications WHERE generic LIKE ?", [f"%{name}%"])

    def lab(self, code, above):
        if not math.isfinite(above):
            raise Refused("invalid input")
        return self.release("SELECT DISTINCT pid FROM observations WHERE code = ? AND value > ?",
                            [check(r"\d{1,7}-\d(:unadjusted)?", code), above])

    def research(self):
        return self.release(RESEARCH)

    def funnel(self):
        """How the research answer is reached. Each step must pass the same privacy guards."""
        met = "SELECT pid FROM medications WHERE generic LIKE '%metformin%'"
        diabetes = "SELECT DISTINCT pid FROM conditions WHERE code = '44054006'"
        adult = f"""SELECT m.pid FROM (SELECT pid, min(start_date) AS d FROM medications
                    WHERE generic LIKE '%metformin%' GROUP BY pid) m
                    JOIN patients p USING (pid) WHERE m.d >= p.adult_on AND m.pid IN ({diabetes})"""
        steps = [("Have type 2 diabetes", diabetes),
                 ("Also took metformin", f"{diabetes} AND pid IN ({met})"),
                 ("Were 18 or over at first metformin", adult),
                 ("Had HbA1c above 5.7% later", RESEARCH)]
        counts = [None] * len(steps)
        # Release the research answer first so that an earlier step can never block it.
        for i in [3, 0, 1, 2]:
            try:
                counts[i] = self.release(steps[i][1])
            except Refused:
                pass
        return [{"step": name, "patients": n} for (name, _), n in zip(steps, counts)]
