import paho.mqtt.client as mqtt
import json
from datetime import datetime, timezone

client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2
)

client.connect("localhost", 1883, 60)
client.loop_start()

while True:
    print("\n--- EV GPS Simulator ---")
    vehicle_id = input("Vehicle ID: ")
    if vehicle_id.lower() == "exit":
        break
    try:
        latitude = float(input("Latitude: "))
        longitude = float(input("Longitude: "))
        speed = float(input("Speed: "))
        hdop = float(input("HDOP: "))
       
        packet = {
            "vehicle_id": vehicle_id,
            "latitude": latitude,
            "longitude": longitude,
            "speed": speed,
            "hdop": hdop,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }

        client.publish(
            f"ev/{vehicle_id}/location",
            json.dumps(packet),
            qos=1
        ).wait_for_publish()

        print("\nPacket published successfully!")
        print(json.dumps(packet, indent=4))

    except ValueError:
        print("Invalid input. Enter numerical values where required.")

client.loop_stop()
client.disconnect()
