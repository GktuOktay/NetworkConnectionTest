from fastapi import FastAPI, Depends, HTTPException, Security, status, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security.api_key import APIKeyHeader
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.database import get_db, init_db_with_retry
from app import crud, schemas, models
from app.utils.report import generate_pdf_report
from app.utils.excel_export import generate_excel_export
from datetime import datetime, timezone
import json

app = FastAPI(title="Internet Connection Monitor API")

# Enable CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

API_KEY_HEADER = APIKeyHeader(name="Authorization", auto_error=False)
API_KEY = "dev-api-key"

# Heartbeat tracking for the collector
last_collector_heartbeat = None
current_network_name = None
collector_measuring = True
collector_pause_reason = None

def verify_api_key(api_key: str = Depends(API_KEY_HEADER)):
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing API Key")
    # Handle Bearer format if passed
    token = api_key.replace("Bearer ", "") if api_key.startswith("Bearer ") else api_key
    if token != API_KEY:
        raise HTTPException(status_code=403, detail="Invalid API Key")
    return token

@app.on_event("startup")
def on_startup():
    init_db_with_retry()

@app.post("/api/metrics/bulk")
def post_metrics_bulk(
    metrics: list[schemas.MetricCreate], 
    db: Session = Depends(get_db),
    token: str = Depends(verify_api_key)
):
    global last_collector_heartbeat, current_network_name, collector_measuring, collector_pause_reason
    last_collector_heartbeat = datetime.now(timezone.utc)
    collector_measuring = True
    collector_pause_reason = None
    if metrics and metrics[0].network_name:
        current_network_name = metrics[0].network_name
    crud.bulk_insert_metrics(db, metrics)
    return {"status": "success", "count": len(metrics)}

@app.post("/api/disconnects/bulk")
def post_disconnects_bulk(
    disconnects: list[schemas.DisconnectEventCreate],
    db: Session = Depends(get_db),
    token: str = Depends(verify_api_key)
):
    global last_collector_heartbeat, current_network_name
    last_collector_heartbeat = datetime.now(timezone.utc)
    if disconnects and disconnects[0].network_name:
        current_network_name = disconnects[0].network_name
    crud.bulk_insert_disconnects(db, disconnects)
    return {"status": "success", "count": len(disconnects)}

@app.post("/api/speedtests/bulk")
def post_speedtests_bulk(
    speedtests: list[schemas.SpeedtestCreate],
    db: Session = Depends(get_db),
    token: str = Depends(verify_api_key)
):
    global last_collector_heartbeat, current_network_name
    last_collector_heartbeat = datetime.now(timezone.utc)
    if speedtests and speedtests[0].network_name:
        current_network_name = speedtests[0].network_name
    crud.bulk_insert_speedtests(db, speedtests)
    return {"status": "success", "count": len(speedtests)}

@app.post("/api/dns/bulk")
def post_dns_bulk(
    dns: list[schemas.DnsMetricCreate],
    db: Session = Depends(get_db),
    token: str = Depends(verify_api_key)
):
    global last_collector_heartbeat
    last_collector_heartbeat = datetime.now(timezone.utc)
    crud.bulk_insert_dns(db, dns)
    return {"status": "success", "count": len(dns)}

@app.get("/api/metrics/aggregate")
def get_metrics_aggregate(
    period: str = "hourly", 
    limit: int = 168, 
    db: Session = Depends(get_db)
):
    # Returns aggregated metrics for charting
    return crud.get_aggregated_metrics(db, period, limit)

@app.get("/api/disconnects", response_model=list[schemas.DisconnectEventOut])
def get_disconnects(
    limit: int = 100, 
    min_duration: int = 0, 
    db: Session = Depends(get_db)
):
    return crud.get_disconnect_events(db, limit, min_duration)

@app.get("/api/speedtests", response_model=list[schemas.SpeedtestOut])
def get_speedtests(
    limit: int = 100, 
    db: Session = Depends(get_db)
):
    return crud.get_speedtests(db, limit)

@app.get("/api/speedtests/aggregate")
def get_speedtests_aggregate(
    period: str = "hourly",
    limit: int = 100,
    db: Session = Depends(get_db)
):
    return crud.get_aggregated_speedtests(db, period, limit)

@app.get("/api/system/status", response_model=schemas.SystemStatusOut)
def get_system_status(db: Session = Depends(get_db)):
    db_size = crud.get_db_size_mb(db)
    ping_count = crud.get_metrics_count(db)
    disc_count = crud.get_disconnects_count(db)
    
    collector_connected = False
    if last_collector_heartbeat:
        # If heartbeat received in the last 15 seconds, collector is considered active
        delta = datetime.now(timezone.utc) - last_collector_heartbeat
        if delta.total_seconds() < 15.0:
            collector_connected = True

    return schemas.SystemStatusOut(
        collector_connected=collector_connected,
        last_heartbeat=last_collector_heartbeat,
        db_connected=True,
        total_ping_records=ping_count,
        total_disconnects=disc_count,
        db_size_mb=db_size,
        version="1.0.0",
        current_network=current_network_name,
        measuring=collector_measuring if collector_connected else False,
        pause_reason=collector_pause_reason if collector_connected else None,
    )

@app.post("/api/system/heartbeat")
def post_heartbeat(
    payload: dict,
    token: str = Depends(verify_api_key),
):
    """Lightweight collector heartbeat — does not write metrics (keeps data intact)."""
    global last_collector_heartbeat, current_network_name, collector_measuring, collector_pause_reason
    last_collector_heartbeat = datetime.now(timezone.utc)
    if payload.get("network_name"):
        current_network_name = payload["network_name"]
    if "measuring" in payload:
        collector_measuring = bool(payload["measuring"])
    collector_pause_reason = payload.get("pause_reason")
    return {"status": "success"}

@app.get("/api/system/timeline")
def get_daily_timeline(date: str, db: Session = Depends(get_db)):
    try:
        parsed_date = datetime.strptime(date, "%Y-%m-%d").date()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
        
    start_time = datetime.combine(parsed_date, datetime.min.time()).replace(tzinfo=timezone.utc)
    end_time = datetime.combine(parsed_date, datetime.max.time()).replace(tzinfo=timezone.utc)
    
    query = text("""
        SELECT time_bucket('1 hour', timestamp) AS hour_bucket,
               count(*) AS record_count
        FROM metrics
        WHERE timestamp >= :start AND timestamp <= :end
        GROUP BY hour_bucket
        ORDER BY hour_bucket ASC
    """)
    res = db.execute(query, {"start": start_time, "end": end_time}).fetchall()
    
    timeline = {i: 0 for i in range(24)}
    for r in res:
        hour = r[0].hour
        timeline[hour] = r[1]
        
    return [{"hour": f"{hour:02d}:00", "count": count} for hour, count in timeline.items()]

@app.get("/api/system/config")
def get_system_config(db: Session = Depends(get_db)):
    committed_speed = crud.get_config(db, "COMMITTED_SPEED", "100")
    ping_targets = crud.get_config(db, "PING_TARGETS", '["8.8.8.8", "1.1.1.1"]')
    ping_interval = crud.get_config(db, "PING_INTERVAL", "3.0")
    speedtest_interval = crud.get_config(db, "SPEEDTEST_INTERVAL", "1800.0")
    disconnect_threshold = crud.get_config(db, "DISCONNECT_THRESHOLD", "3")
    collector_active = crud.get_config(db, "COLLECTOR_ACTIVE", "False")
    network_filter_mode = crud.get_config(db, "NETWORK_FILTER_MODE", "all")
    network_filter_list = crud.get_config(db, "NETWORK_FILTER_LIST", "[]")
    
    return {
        "COMMITTED_SPEED": int(committed_speed),
        "PING_TARGETS": json.loads(ping_targets),
        "PING_INTERVAL": float(ping_interval),
        "SPEEDTEST_INTERVAL": float(speedtest_interval),
        "DISCONNECT_THRESHOLD": int(disconnect_threshold),
        "COLLECTOR_ACTIVE": collector_active.lower() == "true",
        "NETWORK_FILTER_MODE": network_filter_mode if network_filter_mode in ("all", "allowlist", "denylist") else "all",
        "NETWORK_FILTER_LIST": json.loads(network_filter_list),
    }

@app.post("/api/system/config")
def post_system_config(config: dict, db: Session = Depends(get_db)):
    if "COMMITTED_SPEED" in config:
        crud.set_config(db, "COMMITTED_SPEED", str(config["COMMITTED_SPEED"]))
    if "PING_TARGETS" in config:
        crud.set_config(db, "PING_TARGETS", json.dumps(config["PING_TARGETS"]))
    if "PING_INTERVAL" in config:
        crud.set_config(db, "PING_INTERVAL", str(config["PING_INTERVAL"]))
    if "SPEEDTEST_INTERVAL" in config:
        crud.set_config(db, "SPEEDTEST_INTERVAL", str(config["SPEEDTEST_INTERVAL"]))
    if "DISCONNECT_THRESHOLD" in config:
        crud.set_config(db, "DISCONNECT_THRESHOLD", str(config["DISCONNECT_THRESHOLD"]))
    if "COLLECTOR_ACTIVE" in config:
        crud.set_config(db, "COLLECTOR_ACTIVE", str(config["COLLECTOR_ACTIVE"]))
    if "NETWORK_FILTER_MODE" in config:
        mode = str(config["NETWORK_FILTER_MODE"])
        if mode not in ("all", "allowlist", "denylist"):
            raise HTTPException(status_code=400, detail="NETWORK_FILTER_MODE must be all|allowlist|denylist")
        crud.set_config(db, "NETWORK_FILTER_MODE", mode)
    if "NETWORK_FILTER_LIST" in config:
        rules = config["NETWORK_FILTER_LIST"]
        if not isinstance(rules, list):
            raise HTTPException(status_code=400, detail="NETWORK_FILTER_LIST must be a list of strings")
        crud.set_config(db, "NETWORK_FILTER_LIST", json.dumps([str(r) for r in rules]))
    return {"status": "success"}

@app.get("/api/report/generate")
def get_pdf_report(lang: str = "tr", db: Session = Depends(get_db)):
    # 1. Fetch metrics summary
    avg_lat = db.execute(models.Metric.__table__.select().with_only_columns(models.Metric.latency_ms)).fetchall()
    latency_vals = [r[0] for r in avg_lat if r[0] is not None]
    
    total_pings = len(avg_lat)
    avg_latency = sum(latency_vals) / len(latency_vals) if latency_vals else 0
    max_latency = max(latency_vals) if latency_vals else 0
    
    jitter_vals = [r[0] for r in db.execute(models.Metric.__table__.select().with_only_columns(models.Metric.jitter_ms)).fetchall() if r[0] is not None]
    avg_jitter = sum(jitter_vals) / len(jitter_vals) if jitter_vals else 0
    
    lost_count = db.query(models.Metric).filter_by(packet_lost=True).count()
    packet_loss_pct = (lost_count * 100.0 / total_pings) if total_pings > 0 else 0
    
    disconnects = db.query(models.DisconnectEvent).order_by(models.DisconnectEvent.started_at.desc()).all()
    total_disconnect_duration = sum([d.duration_seconds for d in disconnects if d.duration_seconds])
    
    metrics_summary = {
        "total_pings": total_pings,
        "avg_latency": avg_latency,
        "max_latency": max_latency,
        "avg_jitter": avg_jitter,
        "packet_loss_pct": packet_loss_pct,
        "total_disconnect_duration": total_disconnect_duration
    }
    
    speedtests = db.query(models.Speedtest).order_by(models.Speedtest.timestamp.desc()).all()
    
    pdf_bytes = generate_pdf_report(metrics_summary, disconnects, speedtests, lang=lang)
    filename = "internet_monitoring_report.pdf" if lang == "en" else "internet_izleme_raporu.pdf"
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'}
    )


@app.get("/api/report/excel")
def get_excel_export(lang: str = "tr", db: Session = Depends(get_db)):
    """Full dataset export as multi-sheet Excel (.xlsx)."""
    avg_lat = db.execute(models.Metric.__table__.select().with_only_columns(models.Metric.latency_ms)).fetchall()
    latency_vals = [r[0] for r in avg_lat if r[0] is not None]
    total_pings = len(avg_lat)
    avg_latency = sum(latency_vals) / len(latency_vals) if latency_vals else 0
    max_latency = max(latency_vals) if latency_vals else 0
    jitter_vals = [
        r[0]
        for r in db.execute(models.Metric.__table__.select().with_only_columns(models.Metric.jitter_ms)).fetchall()
        if r[0] is not None
    ]
    avg_jitter = sum(jitter_vals) / len(jitter_vals) if jitter_vals else 0
    lost_count = db.query(models.Metric).filter_by(packet_lost=True).count()
    packet_loss_pct = (lost_count * 100.0 / total_pings) if total_pings > 0 else 0

    disconnects = db.query(models.DisconnectEvent).order_by(models.DisconnectEvent.started_at.desc()).all()
    speedtests = db.query(models.Speedtest).order_by(models.Speedtest.timestamp.desc()).all()
    dns_rows = db.query(models.DnsMetric).order_by(models.DnsMetric.timestamp.desc()).all()
    metrics = db.query(models.Metric).order_by(models.Metric.timestamp.asc()).all()
    total_disconnect_duration = sum([d.duration_seconds for d in disconnects if d.duration_seconds])

    metrics_summary = {
        "total_pings": total_pings,
        "avg_latency": avg_latency,
        "max_latency": max_latency,
        "avg_jitter": avg_jitter,
        "packet_loss_pct": packet_loss_pct,
        "total_disconnect_duration": total_disconnect_duration,
    }

    xlsx = generate_excel_export(
        metrics_summary=metrics_summary,
        metrics=metrics,
        disconnects=disconnects,
        speedtests=speedtests,
        dns_rows=dns_rows,
        lang=lang,
    )
    filename = "network_data_export.xlsx" if lang == "en" else "ag_veri_aktarimi.xlsx"
    return Response(
        content=xlsx,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
