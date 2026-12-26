"""
FastAPI - main framework
WS - one to one direct connection 
jinja2templates - rendering HTML using FastAPI
pho.mqtt.client - FasrAPI connection with MQTT
json - json to py data & vice versa
asyncio - asynchronous task and event loop  

"""

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.templating import Jinja2Templates
from models import EVPacket
import paho.mqtt.client as mqtt
import json
import asyncio

"""------------------------------------------------------------------------------------------"""


app = FastAPI()
templates = Jinja2Templates(directory="templates")

"""------------------------------------------------------------------------------------------"""


### Global variables 

# Store latest GPS packet of each vehicle
vehicles = {}
# Store connected browser clients and individual buffers
connected_clients = {}
# FastAPI's main event loop
main_loop = None

"""------------------------------------------------------------------------------------------"""

# Send GPS updates to all connected browsers
async def broadcast(packet):

    for ws, state in connected_clients.items():
        state["updates"][packet["vehicle_id"]] = packet
        state["event"].set()

async def send_updates(ws, state):
    try:
        while True:
            await state["event"].wait()
            state["event"].clear()
            pending = list(state["updates"].values())
            state["updates"].clear()
            for packet in pending:
                await ws.send_json(packet)
    except WebSocketDisconnect:
            pass


"""------------------------------------------------------------------------------------------"""


""" Handles the update part FastAPI take cares of this area ;
-> sends updated to broadcast function 
"""
async def process_packet(packet):

    # Update latest vehicle information
    vehicles[packet.vehicle_id] = packet
    print("Received vehicle:", packet.vehicle_id)
    print("Latitude:", packet.latitude)
    print("Longitude:", packet.longitude)
    # Send packet to browser clients
    await broadcast(packet.model_dump(mode="json"))


# MQTT callback 
"""
-> first it converts to py model
-> Validates using pydantic property
-> transfer the packet to fastAPI function main_loop (mono access of data not both)

"""
def on_message(client, userdata, msg):

    try:
        data = json.loads(msg.payload.decode())

        packet = EVPacket(**data)
        if main_loop is not None:
            asyncio.run_coroutine_threadsafe(
                process_packet(packet),
                main_loop
            )

    except Exception as e:
        print("Invalid packet:", e)



"""------------------------------------------------------------------------------------------"""


""" Starts as the FastAPI starts

-> gets current Fast API loop 
-> connects mqtt_client with local host
-> subscribes to topics for which we need data from
-> we are keepinng mqtt seperate and fastAPI thread seperate

""" 
@app.on_event("startup")
async def startup():

    global main_loop

    main_loop = asyncio.get_running_loop()

    mqtt_client.connect("localhost", 1883, 60)

    mqtt_client.subscribe("ev/+/location")

    mqtt_client.loop_start()


# Shutdown closes aas FastAPI closes

@app.on_event("shutdown")
def shutdown():

    mqtt_client.loop_stop()
    mqtt_client.disconnect()


"""------------------------------------------------------------------------------------------"""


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
async def get_latest():

    return {
        vehicle_id: packet.model_dump(mode="json")
        for vehicle_id, packet in vehicles.items()
    }

"""------------------------------------------------------------------------------------------"""


# WebSocket connection
@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()

    state = {
        "updates": {},
        "event": asyncio.Event()
    }

    connected_clients[ws] = state

    print("Browser connected")

    # Send previously received vehicle data
    for packet in vehicles.values():

        await ws.send_json(
            packet.model_dump(mode="json")
        )
    sender_task = asyncio.create_task(send_updates(ws, state))
    try:

        # Keep connection alive and detect disconnection
        while True:
            await ws.receive_text()

    except WebSocketDisconnect:

        print("Browser disconnected")
    finally:
        sender_task.cancel()
        connected_clients.pop(ws, None)

"""------------------------------------------------------------------------------------------"""


# MQTT client creating and rgistering on_message as call back function (calls when a packet arise)
mqtt_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="EV_Backend"
)

mqtt_client.on_message = on_message
