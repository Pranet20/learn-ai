from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS
from app.database import Base, engine
from app.routes import admin, ai, assessments, auth, career, courses, ml, notes, users


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield
    engine.dispose()


app = FastAPI(title="LearnAI API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

for name, module in (
    ("auth", auth), ("users", users), ("ai", ai), ("assessments", assessments),
    ("courses", courses), ("admin", admin), ("career", career), ("notes", notes), ("ml", ml),
):
    app.include_router(module.router, prefix=f"/api/v1/{name}", tags=[name])


@app.get("/")
async def root():
    return {"message": "LearnAI Backend is Online", "status": "Ready"}
