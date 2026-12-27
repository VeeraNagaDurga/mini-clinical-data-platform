# Prompt for Antigravity
Read the problem PDF (attached), README.md, AI_LOG.md and all the code. Ingestion, cleaning,
the research question and a cross-check exist, tested only on small synthetic data, never on the real files.
Work one step at a time; after each, run tests, explain simply, give a commit message and stop.
Never paste or log patient rows, names or IDs. Never commit data. Record real mistakes in AI_LOG.md.
1. Run on the real data folder. Show only the counts. Investigate anything surprising, including
   duplicates, metformin names, units, future or pre-birth dates and the generic-name rule. Report blank values per column.
2. Privacy: keyed HMAC pseudonyms (key from env variable), no identifiers in any output,
   per-patient date shifting that keeps the answer unchanged (check the leap-year age boundary).
3. FastAPI counts by diagnosis, lab value or drug, plus the research question. Refuse counts under 10.
   No raw SQL from users. Add a differencing-attack script and report what still gets through.
4. More bad-input tests, one-page design note, demo script, fresh-clone test.
