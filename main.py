from fastapi import FastAPI
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional



### Fast API for endpoints
app = FastAPI()

class EVPacket(BaseModel):
    vehicle_id: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed: float = Field(ge=0)
    hdop: float = Field(gt=0)
    timestamp: datetime

@app.get("/")
def home():
    return {"message": "EV Tracking Simulator Running"}