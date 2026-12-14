from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import Base, engine
from app import models
from app.routers import auth, properties, units, tenants, payments, dashboard

Base.metadata.create_all(bind=engine)

app = FastAPI(title="PropHub API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in [auth, properties, units, tenants, payments, dashboard]:
    app.include_router(r.router)

@app.get("/")
def health_check():
    return {"status": "ok", "app": "PropHub API"}