from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .api import router
from .config import settings
from .db import Base, engine
from .reminders import send_due_reminders

@asynccontextmanager
async def lifespan(_):
    Base.metadata.create_all(engine)  # swap for Alembic migrations before production
    sched = BackgroundScheduler()
    sched.add_job(send_due_reminders, "interval", minutes=15)
    sched.start()
    yield
    sched.shutdown()

app = FastAPI(title="JobTrack API", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","), allow_methods=["*"], allow_headers=["*"])
app.include_router(router)

@app.get("/health")
def health(): return {"ok": True}
