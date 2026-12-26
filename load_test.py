
import asyncio
import json
import random
import time

import paho.mqtt.client as mqtt
import websockets

# Configuration
BROKER = "localhost"
MQTT_PORT = 1883
WS_URL = "ws://localhost:8000/ws"

TOTAL_EVS = 20
TOTAL_STUDENTS = 100
UPDATE_INTERVAL = 3

# MQTT client
mqtt_client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="EV_Load_Tester"
)

# Generate initial positions
vehicles = {}

for i in range(TOTAL_EVS):
    vehicle_id = f"EV{i+1:02d}"

    vehicles[vehicle_id] = {
    "vehicle_id": vehicle_id,
    "latitude": 13.0827 + random.uniform(-0.02, 0.02),
    "longitude": 80.2707 + random.uniform(-0.02, 0.02),
    "speed": random.uniform(10, 40),
    "hdop": 1.2,
    "timestamp": time.strftime(
        "%Y-%m-%dT%H:%M:%S",
        time.gmtime()
    )
}


# Publish data from 20 moving EVs
async def simulate_vehicles():

    while True:

        for vehicle_id, data in vehicles.items():

            # Simulate movement
            data["latitude"] += random.uniform(-0.0005, 0.0005)
            data["longitude"] += random.uniform(-0.0005, 0.0005)

            data["speed"] = random.uniform(10, 50)

            data["timestamp"] = time.strftime(
                "%Y-%m-%dT%H:%M:%S",
                time.gmtime()
            )

            topic = f"ev/{vehicle_id}/location"

            mqtt_client.publish(
                topic,
                json.dumps(data)
            )

        print("Published updates from 20 EVs")

        await asyncio.sleep(UPDATE_INTERVAL)


# Simulate one student browser
async def simulate_student(student_id):

    while True:

        try:
            async with websockets.connect(WS_URL) as ws:

                print(f"Student {student_id} connected")

                while True:
                    message = await ws.recv()
                    packet = json.loads(message)

                    print(
                        f"Student {student_id} received "
                        f"{packet['vehicle_id']}"
                    )

        except Exception as e:

            print(f"Student {student_id} disconnected: {e}")

            await asyncio.sleep(2)


# Start everything
async def main():

    mqtt_client.connect(BROKER, MQTT_PORT, 60)
    mqtt_client.loop_start()

    print("MQTT publisher started")

    tasks = [
        asyncio.create_task(simulate_vehicles())
    ]

    for i in range(TOTAL_STUDENTS):
        tasks.append(
            asyncio.create_task(
                simulate_student(i + 1)
            )
        )

    await asyncio.gather(*tasks)


asyncio.run(main())
