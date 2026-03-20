from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.api import projects, traces, annotations, judge, metrics, optimization_runs, model_sweeps, judge_tdd, cost_metrics, prompts


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="TPOT",
    description="Translation Prompt Optimization Tool",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(projects.router, prefix="/api/v1", tags=["projects"])
app.include_router(traces.router, prefix="/api/v1", tags=["traces"])
app.include_router(annotations.router, prefix="/api/v1", tags=["annotations"])
app.include_router(judge.router, prefix="/api/v1", tags=["judge"])
app.include_router(metrics.router, prefix="/api/v1", tags=["metrics"])
app.include_router(optimization_runs.router, prefix="/api/v1", tags=["optimization"])
app.include_router(model_sweeps.router, prefix="/api/v1", tags=["model-sweeps"])
app.include_router(judge_tdd.router, prefix="/api/v1", tags=["judge-tdd"])
app.include_router(cost_metrics.router, prefix="/api/v1", tags=["cost-metrics"])
app.include_router(prompts.router, prefix="/api/v1", tags=["prompts"])


@app.get("/health")
async def health():
    return {"status": "ok"}
