import asyncio
import random
import json
from datetime import datetime
import websockets

SERVER_URL = "ws://127.0.0.1:8080/ws/vitals"
NUM_PATIENTS = 5  # You can change this to 50 or 100 later to stress test it

async def simulate_single_device(patient_id: str):
    """Simulates a wearable smart health device streaming data infinitely"""
    async with websockets.connect(SERVER_URL) as websocket:
        print(f"[{patient_id}] Smartwatch streaming started.")
        
        while True:
            # 85% chance of normal stats, 15% chance of an emergency spike
            if random.random() > 0.15:
                heart_rate = random.randint(65, 95)   # Healthy resting rate
                spo2 = random.randint(95, 100)        # Normal blood oxygen
            else:
                # Simulated health emergency
                heart_rate = random.choice([random.randint(35, 45), random.randint(145, 175)])
                spo2 = random.randint(84, 89)

            payload = {
                "patient_id": patient_id,
                "heart_rate": heart_rate,
                "spo2": spo2,
                "timestamp": datetime.now().isoformat()
            }

            await websocket.send(json.dumps(payload))
            # Stream data every 2 seconds
            await asyncio.sleep(2)

async def main():
    # Run all simulated patient devices at the exact same time
    devices = [simulate_single_device(f"PATIENT-{i:04d}") for i in range(1, NUM_PATIENTS + 1)]
    await asyncio.gather(*devices)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[Simulator] Streaming terminated.")