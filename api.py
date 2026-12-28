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

WEB_DIR = Path(__file__).with_name("web")

@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB_DIR / "index.html")

@app.get("/query", include_in_schema=False)
def query_page():
    return FileResponse(WEB_DIR / "query.html")

@app.get("/data-quality", include_in_schema=False)
def data_quality_page():
    return FileResponse(WEB_DIR / "quality.html")

@app.get("/privacy", include_in_schema=False)
def privacy_page():
    return FileResponse(WEB_DIR / "privacy.html")

@app.get("/assets/ui.css", include_in_schema=False)
def ui_css():
    return FileResponse(WEB_DIR / "ui.css", media_type="text/css")

@app.get("/assets/ui.js", include_in_schema=False)
def ui_js():
    return FileResponse(WEB_DIR / "ui.js", media_type="application/javascript")

@app.get("/quality")
def quality():
    path = Path("output/quality.json")
    if not path.exists():
        raise HTTPException(404, "run the pipeline first")
    return FileResponse(path)

@app.get("/count/funnel")
def funnel():
    return answer("funnel")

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
