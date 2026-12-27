"""Run with: python -m uvicorn api:app   then open http://127.0.0.1:8000/docs"""
import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from queries import CountService, Refused

app = FastAPI(title="Clinical counts")
service = None

def answer(method, *args):
    global service
    if service is None:
        service = CountService(os.environ.get("RESEARCH_DB", "output/research.duckdb"))
    try:
        return {"patients": getattr(service, method)(*args)}
    except Refused as reason:
        raise HTTPException(403, str(reason))

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(Path(__file__).with_name("ui.html"))

@app.get("/count/diagnosis")
def diagnosis(code: str):
    return answer("diagnosis", code)

@app.get("/count/drug")
def drug(name: str):
    return answer("drug", name)

@app.get("/count/lab")
def lab(code: str, above: float):
    return answer("lab", code, above)

@app.get("/count/research-question")
def research():
    return answer("research")
