from fastapi import FastAPI
from app.routes import auth, progress
from app.database import engine, Base

app = FastAPI(title="Auth & Progress Service")

@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

app.include_router(auth.router)
app.include_router(progress.router)

@app.get("/health")
async def health():
    return {"status": "ok"}