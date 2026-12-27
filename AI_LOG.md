# AI log
- Claude wrote the first version of ingestion, cleaning, the research query, the cross-check and one test.
- AI mistake: date columns were converted with CAST, which crashed on 2021-02-30 even after that row was removed. The test caught it; changed to TRY_CAST.
- AI mistake: the "most common unit" rule removed 14,680 lab rows that were mostly valid. Checking real units and value ranges showed it; added explicit fixes instead.
- AI mistake: capping very old ages in the research database changed the age test. The three-way answer check caught it; removed the cap.