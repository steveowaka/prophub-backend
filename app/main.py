
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine, ensure_phase2_columns
from app import models
from app.routers import (
    auth,
    properties,
    units,
    tenants,
    payments,
    dashboard,
    tenant,
    maintenance,
)

Base.metadata.create_all(bind=engine)
ensure_phase2_columns(engine)

app = FastAPI(title="PropHub API")

allowed_origins = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in [
    auth,
    properties,
    units,
    tenants,
    payments,
    dashboard,
    tenant,
    maintenance,
]:
    app.include_router(r.router)


@app.get("/")
def health_check():
    return {"status": "ok", "app": "PropHub API"}