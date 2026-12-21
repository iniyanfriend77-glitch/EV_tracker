from fastapi import FastAPI
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from fastapi import Request
from fastapi.templating import Jinja2Templates
templates = Jinja2Templates(directory="templates")


### Fast API for endpoints
app = FastAPI()

### EV packet structured Pydantic model

class EVPacket(BaseModel):
    vehicle_id: str
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    speed: float = Field(ge=0)
    hdop: float = Field(gt=0)
    timestamp: datetime



latest_packet = None
@app.post("/track")
async def receive_packet(request: Request, packet: EVPacket):

    global latest_packet
    latest_packet = packet

    return {
        "message": "Packet received successfully",
        "vehicle_id": packet.vehicle_id
    }

@app.get("/map")
async def show_map(request: Request):

    if latest_packet is None:
        return {"message": "No vehicle data received yet"}

    return templates.TemplateResponse(
        request=request,
        name="maps.html",
        context={
            "latitude": latest_packet.latitude,
            "longitude": latest_packet.longitude,
            "vehicle_id": latest_packet.vehicle_id
        }
    )

@app.get("/")
async def getter():
    return """<h1>HI <\
        h1>"""