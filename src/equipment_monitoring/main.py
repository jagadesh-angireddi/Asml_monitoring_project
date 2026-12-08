from fastapi import FastAPI, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from equipment_monitoring.core.config import settings
from equipment_monitoring.db.dependencies import get_db
from equipment_monitoring.api.routes import event_codes, tasks
from equipment_monitoring.api.routes import simulator
from equipment_monitoring.api.routes import events

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Scheduled Equipment Event Monitoring API"
)

app.include_router(event_codes.router)
app.include_router(tasks.router)
app.include_router(simulator.router)
app.include_router(events.router)


@app.get("/")
def root():
    return {
        "message": "Equipment Monitoring API is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/health/db")
def database_health(db: Session = Depends(get_db)):

    db.execute(text("SELECT 1"))

    return {
        "database": "connected"
    }