import asyncio
import aiosqlite
from fastapi import FastAPI, WebSocket, WebSocketDisconnect

app = FastAPI()
DB_FILE = "telehealth.db"

# 1. Async Database Initialization
async def init_db():
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS vitals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id TEXT,
                heart_rate INTEGER,
                spo2 INTEGER,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()

# Call this during startup
@app.on_event("startup")
async def startup_event():
    await init_db()

# 2. Non-blocking Async Database Write
async def save_vitals_async(patient_id: str, heart_rate: int, spo2: int):
    async with aiosqlite.connect(DB_FILE) as db:
        await db.execute(
            "INSERT INTO vitals (patient_id, heart_rate, spo2) VALUES (?, ?, ?)",
            (patient_id, heart_rate, spo2)
        )
        await db.commit()

# 3. Non-blocking Async Fetch for the Chart API
@app.get("/api/vitals/{patient_id}")
async def get_vitals_history(patient_id: str):
    async with aiosqlite.connect(DB_FILE) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT heart_rate, spo2, timestamp FROM vitals WHERE patient_id = ? ORDER BY timestamp DESC LIMIT 20",
            (patient_id,)
        ) as cursor:
            rows = await cursor.fetchall()
            # Reverse to show chronological order on chart
            history = [{"heart_rate": r["heart_rate"], "spo2": r["spo2"], "timestamp": r["timestamp"]} for r in rows][::-1]
            return {"patient_id": patient_id, "history": history}