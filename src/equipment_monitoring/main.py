from fastapi import FastAPI
from equipment_monitoring.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Scheduled Equipment Event Monitoring API"
)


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