
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from models import EVPacket

import paho.mqtt.client as mqtt
import json
import asyncio


app = FastAPI()

templates = Jinja2Templates(directory="templates")

# Store latest GPS packet of each vehicle
vehicles = {}

# Store connected browser clients
connected_clients = []

# FastAPI's main event loop
main_loop = None


# Send GPS updates to all connected browsers
async def broadcast(packet):

    disconnected = []

    for ws in connected_clients:
        try:
            await ws.send_json(packet)

        except Exception:
            disconnected.append(ws)

    for ws in disconnected:
        if ws in connected_clients:
            connected_clients.remove(ws)


# MQTT callback
def on_message(client, userdata, msg):

    try:
        data = json.loads(msg.payload.decode())

        packet = EVPacket(**data)

        # Update latest vehicle information
        vehicles[packet.vehicle_id] = packet

        print("Received vehicle:", packet.vehicle_id)
        print("Latitude:", packet.latitude)
        print("Longitude:", packet.longitude)

        # Send packet to browser clients
        if main_loop is not None:
            asyncio.run_coroutine_threadsafe(
                broadcast(packet.model_dump(mode="json")),
                main_loop
            )

    except Exception as e:
        print("Invalid packet:", e)


# MQTT client
mqtt_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="EV_Backend"
)

mqtt_client.on_message = on_message


# Startup
@app.on_event("startup")
async def startup():

    global main_loop

    main_loop = asyncio.get_running_loop()

    mqtt_client.connect("localhost", 1883, 60)

    mqtt_client.subscribe("ev/+/location")

    mqtt_client.loop_start()


# Shutdown
@app.on_event("shutdown")
def shutdown():

    mqtt_client.loop_stop()
    mqtt_client.disconnect()


# Home route
@app.get("/")
def home():

    return {
        "message": "EV MQTT Tracking Backend Running"
    }


# Display map
@app.get("/map")
def show_map(request: Request):

    return templates.TemplateResponse(
        request=request,
        name="maps.html",
        context={}
    )


# Latest vehicle data
@app.get("/latest")
def get_latest():

    return {
        vehicle_id: packet.model_dump(mode="json")
        for vehicle_id, packet in vehicles.items()
    }


# WebSocket connection
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()

    connected_clients.append(ws)

    print("Browser connected")

    # Send previously received vehicle data
    for packet in vehicles.values():

        await ws.send_json(
            packet.model_dump(mode="json")
        )

    try:

        # Keep connection alive and detect disconnection
        while True:
            await ws.receive_text()

    except WebSocketDisconnect:

        print("Browser disconnected")

        if ws in connected_clients:
            connected_clients.remove(ws)
