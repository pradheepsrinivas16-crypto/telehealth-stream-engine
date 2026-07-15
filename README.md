# 🏥 Real-Time Telehealth Ingestion & Operations Engine

An enterprise-grade remote patient monitoring platform designed to ingest high-frequency IoT vital logs, handle automated critical threshold alerts asynchronously, cache device state, and serve historical analytics.

## 🏗️ System Architecture Overview
- **Ingestion Engine:** FastAPI WebSockets handling persistent real-time streams from connected simulated devices.
- **Fast Storage Layer:** Structured SQL database mapping historical metrics with composite indexing optimized for time-series lookups.
- **Asynchronous Worker Pool:** Decoupled background task runners handling immediate critical threshold alerts without blocking core ingestion I/O loops.
- **Analytics Portal:** Vanilla JS frontend rendering real-time UI components and dynamic dual-axis charts via Chart.js powered by REST API handlers.

## 🛠️ Project Layout
- `server.py` - Core engine handling WebSocket pipes, background workers, and the analytics REST API.
- `simulator.py` - Smartwatch device telemetry simulator streaming synthetic metrics.
- `index.html` - Operation portal rendering patient updates and Chart.js graphs.
- `telehealth.db` - Persistent relational storage file.

## 🚀 Local Deployment Setup
1. **Install Dependencies:**
   ```bash
   pip install fastapi uvicorn