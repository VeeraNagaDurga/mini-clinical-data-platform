# Mini Clinical Data Platform

Turns raw patient CSVs into a de-identified research database that answers in counts only.

## Setup and run
    python -m pip install -r requirements.txt
    python run.py --data <folder with the four CSVs>

The run cleans the data, writes `output/audit.csv` and `output/research.duckdb`, and answers the
research question three ways. It fails if the answers differ.

## Query API
    python -m uvicorn api:app        # then open http://127.0.0.1:8000/docs

## Tests and bad-input demo
    python -m pytest
    python demo.py

## Secret key
IDs and date shifts come from `CLINICAL_KEY`, or a random `secret.key` created on first run.
Never commit it. The same key gives the same IDs.

Data: Coherent Data Set, MITRE, CC BY 4.0. No data is included in this repository.
