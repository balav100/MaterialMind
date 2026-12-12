"""Typed inference API and local scientific reference retrieval."""

from contextlib import asynccontextmanager
import json
from pathlib import Path
import threading
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, model_validator
from sklearn.feature_extraction.text import TfidfVectorizer
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from material.model import DATA, FEATURES, StrengthStudy

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = json.loads((DATA.parent / "references.json").read_text())
SEARCH = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
REFERENCE_INDEX = SEARCH.fit_transform(f"{doc['title']} {doc['note']} {doc['topics']}" for doc in REFERENCES)
Mass = Annotated[float, Field(ge=0, le=2000, allow_inf_nan=False)]


class Mix(BaseModel):
    cement: Mass
    slag: Mass
    fly_ash: Mass
    water: Mass
    superplasticizer: Mass
    coarse: Mass
    fine: Mass
    age: Annotated[int, Field(ge=1, le=365)]

    @model_validator(mode="after")
    def physical_bounds(self):
        binder = self.cement + self.slag + self.fly_ash
        if binder < 10 or self.water < 20 or not 0.10 <= self.water / binder <= 2.0:
            raise ValueError("Use at least 10 kg/m³ binder, 20 kg/m³ water and a water-to-binder ratio from 0.10 to 2.00.")
        return self


class RequestMixes(BaseModel):
    mixes: Annotated[list[Mix], Field(min_length=1, max_length=4)]


@asynccontextmanager
async def lifespan(app):
    app.state.study = await run_in_threadpool(StrengthStudy.fit)
    yield


app = FastAPI(title="MaterialMind", version="0.1.0", lifespan=lifespan)
slots = threading.BoundedSemaphore(2)


@app.middleware("http")
async def request_bounds(request: Request, call_next):
    if request.method == "POST":
        try:
            length = int(request.headers.get("content-length", "0"))
        except ValueError:
            return JSONResponse({"detail": "Invalid Content-Length."}, status_code=400)
        if not 0 < length <= 4096:
            return JSONResponse({"detail": "Send a JSON body under 4 KB with Content-Length."}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/benchmark")
def benchmark(request: Request):
    return request.app.state.study.evaluation


@app.get("/api/sample")
def sample(request: Request):
    rows = request.app.state.study.mixtures.iloc[[0, 30, 90]]
    return [
        {"mix": row[FEATURES].to_dict(), "measured_mpa": float(row.strength)}
        for _, row in rows.iterrows()
    ]


@app.get("/api/dataset.csv")
def sample_csv():
    return Response(DATA.read_bytes(), media_type="text/csv", headers={
        "Content-Disposition": 'attachment; filename="uci-concrete-strength.csv"',
    })


@app.post("/api/predict")
def predict(payload: RequestMixes, request: Request, response: Response):
    if not slots.acquire(blocking=False):
        raise HTTPException(503, "The model is busy. Try again shortly.", headers={"Retry-After": "2"})
    try:
        study = request.app.state.study
        response.headers["Cache-Control"] = "no-store"
        return {"predictions": [study.predict(mix.model_dump()) for mix in payload.mixes]}
    finally:
        slots.release()


@app.get("/api/references")
def references(q: Annotated[str, Query(min_length=2, max_length=100)]):
    ranking = (REFERENCE_INDEX @ SEARCH.transform([q]).T).toarray().ravel()
    matches = [
        {key: doc[key] for key in ("title", "source", "url", "note")}
        for index in ranking.argsort()[::-1] if ranking[index] > 0 for doc in [REFERENCES[index]]
    ]
    return {"results": matches[:3]}


if (ROOT / "web" / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True))
