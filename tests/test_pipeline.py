import csv
from run import run

def write(path, header, rows):
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([header, *rows])

def test_edge_cases(tmp_path):
    ids = ["ok", "child", "sameday", "mmol", "badunit"]
    births = ["1970-01-01", "2002-06-02", "1970-01-01", "1970-01-01", "1970-01-01"]
    write(tmp_path / "patients.csv", ["Id", "BIRTHDATE"], zip(ids, births))
    write(tmp_path / "conditions.csv", ["PATIENT", "CODE", "START", "STOP"],
          [[i, "44054006", "2010-01-01", ""] for i in ids + ["ghost"]])
    meds = [[i, "860975", "Metformin 500 MG / Sitagliptin", "2020-06-01T23:30:00Z", ""] for i in ids]
    write(tmp_path / "medications.csv", ["PATIENT", "CODE", "DESCRIPTION", "START", "STOP"], meds + [meds[0]])
    obs = [["ok", "2020-06-02", "6.0", "%"], ["child", "2020-07-01", "8", "%"],
           ["sameday", "2020-06-01", "8", "%"], ["mmol", "2020-07-01", "53", "mmol/mol"],
           ["badunit", "2020-07-01", "8", "mg/dL"], ["ok", "2021-02-30", "8", "%"]]
    write(tmp_path / "observations.csv", ["PATIENT", "CODE", "DATE", "VALUE", "UNITS"],
          [[p, "4548-4", d, v, u] for p, d, v, u in obs])
    assert run(tmp_path, tmp_path / "out") == 2   # "ok" and "mmol"
