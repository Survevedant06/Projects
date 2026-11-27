from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional
from datetime import datetime, timezone, timedelta
from sqlmodel import Session, create_engine, SQLModel, select, text, delete, delete, text

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, BackgroundTasks, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlmodel import Session, create_engine, SQLModel, select, text, delete

from app.services.scanner.orchestrator import ScanOrchestrator
from app.services.alerting.webhooks import DiscordAlerter, SlackAlerter
from app.core.config import settings
from app.models import Target, ScanResult
import logging
import asyncio
import uuid

logger = logging.getLogger(__name__)

# ── Database Setup ────────────────────────────────────────────────────────────
connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(settings.DATABASE_URL, connect_args=connect_args)

def get_session():
    with Session(engine) as session:
        yield session

def _ensure_sqlite_columns() -> None:
    """Safely add new columns to existing SQLite tables if upgrading in-place."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        target_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(target)")).fetchall()}
        if "trust_score" not in target_cols:
            conn.execute(text("ALTER TABLE target ADD COLUMN trust_score INTEGER"))
        if "risk_level" not in target_cols:
            conn.execute(text("ALTER TABLE target ADD COLUMN risk_level VARCHAR"))

        scan_cols = {row[1] for row in conn.execute(text("PRAGMA table_info(scanresult)")).fetchall()}
        if "target_url" not in scan_cols:
            conn.execute(text("ALTER TABLE scanresult ADD COLUMN target_url VARCHAR"))
        if "trust_score" not in scan_cols:
            conn.execute(text("ALTER TABLE scanresult ADD COLUMN trust_score INTEGER DEFAULT 100"))
        if "risk_level" not in scan_cols:
            conn.execute(text("ALTER TABLE scanresult ADD COLUMN risk_level VARCHAR DEFAULT 'Low'"))
        if "insights" not in scan_cols:
            conn.execute(text("ALTER TABLE scanresult ADD COLUMN insights JSON DEFAULT '[]'"))

# ── WebSocket Connection Manager ──────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._connections.append(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        if websocket in self._connections:
            self._connections.remove(websocket)

    async def broadcast(self, data: dict) -> None:
        dead: list[WebSocket] = []
        for ws in self._connections:
            try:
                await ws.send_json(data)
            except Exception:
                dead.append(ws)
        for ws in dead:
            if ws in self._connections:
                self._connections.remove(ws)

manager = ConnectionManager()

# ── Alerting ──────────────────────────────────────────────────────────────────
def get_alerters():
    alerters = []
    if settings.DISCORD_WEBHOOK_URL:
        alerters.append(DiscordAlerter(settings.DISCORD_WEBHOOK_URL))
    if settings.SLACK_WEBHOOK_URL:
        alerters.append(SlackAlerter(settings.SLACK_WEBHOOK_URL))
    return alerters

async def alert_if_unhealthy(scan_event: dict) -> None:
    status = scan_event.get("aggregate_status", "error")
    if status in ("warn", "fail", "error"):
        alerters = get_alerters()
        await asyncio.gather(*[a.send(scan_event) for a in alerters])

# ── Persistence & Broadcast ───────────────────────────────────────────────────
async def publish_scan_event(event: dict) -> None:
    # 1. Broadcast to UI
    await manager.broadcast(event)
    
    # 2. If completed, persist to DB and Alert
    if event.get("event") == "scan_completed":
        try:
            with Session(engine) as session:
                target = session.exec(select(Target).where(Target.url == event["target"])).first()
                if target:
                    result = ScanResult(
                        target_id=target.id,
                        target_url=target.url,
                        scan_id=event["scan_id"],
                        aggregate_status=event["aggregate_status"],
                        trust_score=event.get("trust_score", 100),
                        risk_level=event.get("risk_level", "Low"),
                        duration_ms=event.get("duration_ms", 0),
                        started_at=datetime.fromisoformat(event["started_at"]),
                        finished_at=datetime.fromisoformat(event["finished_at"]),
                        checks=event.get("checks", []),
                        insights=event.get("insights", []),
                    )
                    session.add(result)
                    target.last_scanned_at = result.finished_at
                    target.last_status = result.aggregate_status
                    target.trust_score = result.trust_score
                    target.risk_level = result.risk_level
                    session.add(target)
                    session.commit()
        except Exception as exc:
            logger.exception("Failed to persist scan result for %s: %s", event.get("target"), exc)
        
        # Trigger alerts
        try:
            await alert_if_unhealthy(event)
        except Exception as exc:
            logger.exception("Failed to dispatch alerts for %s: %s", event.get("target"), exc)


async def run_scan_background(target_id: int, target_url: str, scan_id: str) -> None:
    """Isolated background scan worker with its own error boundary and DB fallback."""
    started_at = datetime.now(tz=timezone.utc)
    orchestrator = ScanOrchestrator(publish_fn=publish_scan_event)
    try:
        await orchestrator.run_scan(target_url, scan_id)
    except Exception as exc:
        logger.exception("Unhandled error in background scan id=%s target=%s: %s", scan_id, target_url, exc)
        finished_at = datetime.now(tz=timezone.utc)
        fallback_event = {
            "event": "scan_completed",
            "scan_id": scan_id,
            "target": target_url,
            "aggregate_status": "error",
            "trust_score": 0,
            "risk_level": "Critical",
            "insights": [f"CRITICAL: Scan failed unexpectedly: {exc}"],
            "duration_ms": int((finished_at - started_at).total_seconds() * 1000),
            "started_at": started_at.isoformat(),
            "finished_at": finished_at.isoformat(),
            "checks": [],
        }
        await publish_scan_event(fallback_event)

# ── Application lifecycle ─────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    logger.info("Initializing Database...")
    SQLModel.metadata.create_all(engine)
    _ensure_sqlite_columns()
    yield
    logger.info("Shutting down...")

# ── FastAPI app ───────────────────────────────────────────────────────────────
app = FastAPI(title="SentryStream API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── REST Endpoints ────────────────────────────────────────────────────────────
class TargetCreate(BaseModel):
    url: str
    label: Optional[str] = None

class TargetUpdate(BaseModel):
    label: Optional[str] = None

@app.get("/api/v1/targets", response_model=List[Target])
async def list_targets(session: Session = Depends(get_session)):
    return session.exec(select(Target).order_by(Target.created_at.desc(), Target.id.desc())).all()

@app.post("/api/v1/targets", response_model=Target)
async def create_target(
    data: TargetCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session),
):
    url = data.url.strip()
    if not url:
        raise HTTPException(status_code=422, detail="Target URL cannot be empty")
    if not url.startswith(("http://", "https://")):
        url = f"https://{url}"

    target = session.exec(select(Target).where(Target.url == url)).first()
    if target:
        target.last_status = "scanning"
        target.created_at = datetime.now(tz=timezone.utc)
        if data.label is not None:
            target.label = data.label
        session.add(target)
        session.commit()
        session.refresh(target)
    else:
        target = Target(url=url, label=data.label, last_status="scanning")
        session.add(target)
        session.commit()
        session.refresh(target)

    scan_id = str(uuid.uuid4())
    background_tasks.add_task(run_scan_background, target.id, target.url, scan_id)
    return target

@app.delete("/api/v1/targets/{target_id}")
async def delete_target(target_id: int, session: Session = Depends(get_session)):
    target = session.get(Target, target_id)
    if not target:
        raise HTTPException(status_code=404, detail="Target not found")
    session.delete(target)
    session.commit()
    return {"message": "Target deleted"}

@app.patch("/api/v1/targets/{target_id}", response_model=Target)
async def update_target(target_id: int, data: TargetUpdate, session: Session = Depends(get_session)):
    target = session.get(Target, target_id)
    if not target:
        raise HTTPException(status_code=404, detail="Target not found")
    if data.label is not None:
        target.label = data.label
    session.add(target)
    session.commit()
    session.refresh(target)
    return target

@app.post("/api/v1/scans", status_code=202)
async def trigger_scan(
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    targets = session.exec(select(Target)).all()
    if not targets:
        return {"message": "No targets to scan"}
    
    for t in targets:
        t.last_status = "scanning"
        session.add(t)
    session.commit()

    for t in targets:
        scan_id = str(uuid.uuid4())
        background_tasks.add_task(run_scan_background, t.id, t.url, scan_id)

    return {"message": f"Scans queued for {len(targets)} target(s)"}

@app.post("/api/v1/scans/target/{target_id}", status_code=202)
async def trigger_single_scan(
    target_id: int,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_session)
):
    target = session.get(Target, target_id)
    if not target:
        raise HTTPException(status_code=404, detail="Target not found")
    target.last_status = "scanning"
    session.add(target)
    session.commit()

    scan_id = str(uuid.uuid4())
    background_tasks.add_task(run_scan_background, target.id, target.url, scan_id)
    return {"message": f"Scan queued for {target.url}", "scan_id": scan_id}

@app.get("/api/v1/scans/history", response_model=List[ScanResult])
async def get_scan_history(limit: int = 50, session: Session = Depends(get_session)):
    results = session.exec(
        select(ScanResult).order_by(ScanResult.finished_at.desc(), ScanResult.id.desc()).limit(limit)
    ).all()
    target_map = {t.id: t.url for t in session.exec(select(Target)).all()}
    for r in results:
        if not r.target_url:
            r.target_url = target_map.get(r.target_id)
    return results

@app.get("/api/v1/scans/history/{target_id}", response_model=List[ScanResult])
async def get_target_scan_history(target_id: int, limit: int = 20, session: Session = Depends(get_session)):
    results = session.exec(
        select(ScanResult).where(ScanResult.target_id == target_id)
        .order_by(ScanResult.finished_at.desc()).limit(limit)
    ).all()
    target = session.get(Target, target_id)
    if target:
        for r in results:
            if not r.target_url:
                r.target_url = target.url
    return results

# ── Demo Reset Endpoint ──────────────────────────────────────────────────────
@app.post("/api/v1/demo/reset")
async def reset_demo_database(session: Session = Depends(get_session)):
    session.exec(delete(ScanResult))
    session.exec(delete(Target))
    session.commit()
    return {"status": "ok", "targets_count": 0}


# ── WebSocket Endpoint ────────────────────────────────────────────────────────
@app.websocket("/ws/scans")
async def websocket_scan_feed(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)


