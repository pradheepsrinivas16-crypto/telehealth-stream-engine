import asyncio
import json
import sqlite3
from datetime import datetime
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Enterprise Telehealth Engine")

# Fix CORS rules so the browser can query our historical API safely
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

vitals_cache = {}
dashboard_connections: list[WebSocket] = []

HEART_RATE_MAX = 140
HEART_RATE_MIN = 50
SPO2_MIN = 90

def init_db():
    conn = sqlite3.connect("telehealth.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS patient_vitals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT NOT NULL,
            heart_rate INTEGER NOT NULL,
            spo2 INTEGER NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_patient_time ON patient_vitals (patient_id, timestamp)")
    conn.commit()
    conn.close()

init_db()

async def alert_worker_queue(patient_id: str, heart_rate: int, spo2: int):
    await asyncio.sleep(0.1)
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"\n[🚨 ALARM WORKER] EMERGENCY ALERT DISPATCHED FOR {patient_id} AT {timestamp}!")
    print(f"   [REASON] Critical Vitals Detected -> HR: {heart_rate} BPM | SpO2: {spo2}%")
    print("   [ACTION] Dispatching SMS payload via Mock Gateway API Pipeline...\n")

async def process_incoming_telemetry(data: dict):
    patient_id = data.get("patient_id")
    heart_rate = data.get("heart_rate")
    spo2 = data.get("spo2")
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    vitals_cache[patient_id] = {
        "heart_rate": heart_rate,
        "spo2": spo2,
        "last_updated": timestamp
    }

    conn = sqlite3.connect("telehealth.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO patient_vitals (patient_id, heart_rate, spo2, timestamp) VALUES (?, ?, ?, ?)",
        (patient_id, heart_rate, spo2, timestamp)
    )
    conn.commit()
    conn.close()

    is_critical = heart_rate > HEART_RATE_MAX or heart_rate < HEART_RATE_MIN or spo2 < SPO2_MIN

    if is_critical:
        asyncio.create_task(alert_worker_queue(patient_id, heart_rate, spo2))

    if dashboard_connections:
        payload = json.dumps({
            "patient_id": patient_id,
            "heart_rate": heart_rate,
            "spo2": spo2,
            "timestamp": timestamp,
            "is_critical": is_critical
        })
        await asyncio.gather(*[conn.send_text(payload) for conn in dashboard_connections])

@app.websocket("/ws/vitals")
async def vitals_stream_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            raw_packet = await websocket.receive_text()
            vitals_data = json.loads(raw_packet)
            await process_incoming_telemetry(vitals_data)
    except WebSocketDisconnect:
        pass

@app.websocket("/ws/dashboard")
async def dashboard_endpoint(websocket: WebSocket):
    await websocket.accept()
    dashboard_connections.append(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        dashboard_connections.remove(websocket)

@app.get("/api/patients/{patient_id}/history")
async def get_patient_history(patient_id: str):
    conn = sqlite3.connect("telehealth.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT heart_rate, spo2, timestamp 
        FROM patient_vitals 
        WHERE patient_id = ? 
        ORDER BY id DESC 
        LIMIT 20
    """, (patient_id,))
    rows = cursor.fetchall()
    conn.close()
    
    history = [
        {"heart_rate": row[0], "spo2": row[1], "timestamp": row[2]}
        for row in reversed(rows)
    ]
    return {"patient_id": patient_id, "history": history}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8080)