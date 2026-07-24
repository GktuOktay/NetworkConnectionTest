from sqlalchemy.orm import Session
from sqlalchemy import text, desc
from app import models, schemas
from datetime import datetime, timedelta

def bulk_insert_metrics(db: Session, metrics: list[schemas.MetricCreate]):
    for m in metrics:
        # Check if record already exists to avoid unique constraint violations
        existing = db.query(models.Metric).filter_by(timestamp=m.timestamp, target=m.target).first()
        if not existing:
            db_item = models.Metric(
                timestamp=m.timestamp,
                target=m.target,
                latency_ms=m.latency_ms,
                packet_lost=m.packet_lost,
                jitter_ms=m.jitter_ms,
                network_name=m.network_name
            )
            db.add(db_item)
    db.commit()

def bulk_insert_disconnects(db: Session, disconnects: list[schemas.DisconnectEventCreate]):
    for d in disconnects:
        # Match within a small tolerance (1 second) to account for database precision or formatting differences
        existing = db.query(models.DisconnectEvent).filter(
            models.DisconnectEvent.started_at >= d.started_at - timedelta(seconds=1),
            models.DisconnectEvent.started_at <= d.started_at + timedelta(seconds=1)
        ).first()
        if not existing:
            db_item = models.DisconnectEvent(
                started_at=d.started_at,
                ended_at=d.ended_at,
                duration_seconds=d.duration_seconds,
                traceroute_snapshot=d.traceroute_snapshot,
                network_name=d.network_name
            )
            db.add(db_item)
        else:
            # Update fields if incoming payload has them
            if d.ended_at:
                existing.ended_at = d.ended_at
                existing.duration_seconds = d.duration_seconds
            if d.traceroute_snapshot:
                existing.traceroute_snapshot = d.traceroute_snapshot
            if d.network_name:
                existing.network_name = d.network_name
    db.commit()

def bulk_insert_speedtests(db: Session, speedtests: list[schemas.SpeedtestCreate]):
    for s in speedtests:
        existing = db.query(models.Speedtest).filter_by(timestamp=s.timestamp).first()
        if not existing:
            db_item = models.Speedtest(
                timestamp=s.timestamp,
                download_mbps=s.download_mbps,
                upload_mbps=s.upload_mbps,
                ping_ms=s.ping_ms,
                server_name=s.server_name,
                network_name=s.network_name
            )
            db.add(db_item)
    db.commit()

def bulk_insert_dns(db: Session, dns: list[schemas.DnsMetricCreate]):
    for d in dns:
        existing = db.query(models.DnsMetric).filter_by(timestamp=d.timestamp, domain=d.domain).first()
        if not existing:
            db_item = models.DnsMetric(
                timestamp=d.timestamp,
                domain=d.domain,
                resolve_time_ms=d.resolve_time_ms,
                success=d.success
            )
            db.add(db_item)
    db.commit()

def get_disconnect_events(db: Session, limit: int = 100, min_duration: int = 0):
    query = db.query(models.DisconnectEvent)
    if min_duration > 0:
        query = query.filter(models.DisconnectEvent.duration_seconds >= min_duration)
    return query.order_by(desc(models.DisconnectEvent.started_at)).limit(limit).all()

def get_speedtests(db: Session, limit: int = 100):
    return db.query(models.Speedtest).order_by(desc(models.Speedtest.timestamp)).limit(limit).all()

def get_aggregated_metrics(db: Session, period: str, limit: int = 168):
    # Fetch aggregated metrics
    # periods: minutely, hourly, daily, weekly
    if period == "minutely":
        query = text("""
            SELECT time_bucket('1 minute', timestamp) AS bucket,
                   target,
                   avg(latency_ms) AS avg_latency,
                   max(latency_ms) AS max_latency,
                   avg(jitter_ms) AS avg_jitter,
                   (count(*) FILTER (WHERE packet_lost) * 100.0 / count(*)) AS packet_loss_pct
            FROM metrics
            GROUP BY bucket, target
            ORDER BY bucket DESC
            LIMIT :limit
        """)
    elif period == "daily":
        query = text("""
            SELECT time_bucket('1 day', timestamp) AS bucket,
                   target,
                   avg(latency_ms) AS avg_latency,
                   max(latency_ms) AS max_latency,
                   avg(jitter_ms) AS avg_jitter,
                   (count(*) FILTER (WHERE packet_lost) * 100.0 / count(*)) AS packet_loss_pct
            FROM metrics
            GROUP BY bucket, target
            ORDER BY bucket DESC
            LIMIT :limit
        """)
    elif period == "weekly":
        query = text("""
            SELECT time_bucket('7 days', timestamp) AS bucket,
                   target,
                   avg(latency_ms) AS avg_latency,
                   max(latency_ms) AS max_latency,
                   avg(jitter_ms) AS avg_jitter,
                   (count(*) FILTER (WHERE packet_lost) * 100.0 / count(*)) AS packet_loss_pct
            FROM metrics
            GROUP BY bucket, target
            ORDER BY bucket DESC
            LIMIT :limit
        """)
    else: # Default hourly
        query = text("""
            SELECT time_bucket('1 hour', timestamp) AS bucket,
                   target,
                   avg(latency_ms) AS avg_latency,
                   max(latency_ms) AS max_latency,
                   avg(jitter_ms) AS avg_jitter,
                   (count(*) FILTER (WHERE packet_lost) * 100.0 / count(*)) AS packet_loss_pct
            FROM metrics
            GROUP BY bucket, target
            ORDER BY bucket DESC
            LIMIT :limit
        """)
        
    result = db.execute(query, {"limit": limit}).fetchall()
    return [
        {
            "timestamp": r[0].isoformat(),
            "target": r[1],
            "avg_latency_ms": r[2],
            "max_latency_ms": r[3],
            "avg_jitter_ms": r[4],
            "packet_loss_pct": r[5]
        }
        for r in result
    ]

def get_aggregated_speedtests(db: Session, period: str, limit: int = 100):
    if period == "minutely":
        query = text("""
            SELECT timestamp AS bucket,
                   download_mbps,
                   upload_mbps,
                   ping_ms,
                   server_name
            FROM speedtests
            ORDER BY timestamp DESC
            LIMIT :limit
        """)
    elif period == "daily":
        query = text("""
            SELECT time_bucket('1 day', timestamp) AS bucket,
                   avg(download_mbps) AS download_mbps,
                   avg(upload_mbps) AS upload_mbps,
                   avg(ping_ms) AS ping_ms,
                   'Average' AS server_name
            FROM speedtests
            GROUP BY bucket
            ORDER BY bucket DESC
            LIMIT :limit
        """)
    elif period == "weekly":
        query = text("""
            SELECT time_bucket('7 days', timestamp) AS bucket,
                   avg(download_mbps) AS download_mbps,
                   avg(upload_mbps) AS upload_mbps,
                   avg(ping_ms) AS ping_ms,
                   'Average' AS server_name
            FROM speedtests
            GROUP BY bucket
            ORDER BY bucket DESC
            LIMIT :limit
        """)
    else: # Default hourly
        query = text("""
            SELECT time_bucket('1 hour', timestamp) AS bucket,
                   avg(download_mbps) AS download_mbps,
                   avg(upload_mbps) AS upload_mbps,
                   avg(ping_ms) AS ping_ms,
                   'Average' AS server_name
            FROM speedtests
            GROUP BY bucket
            ORDER BY bucket DESC
            LIMIT :limit
        """)
        
    result = db.execute(query, {"limit": limit}).fetchall()
    return [
        {
            "timestamp": r[0].isoformat(),
            "download_mbps": r[1],
            "upload_mbps": r[2],
            "ping_ms": r[3],
            "server_name": r[4]
        }
        for r in result
    ]

def get_db_size_mb(db: Session) -> float:
    try:
        res = db.execute(text("SELECT pg_database_size(current_database());")).scalar()
        return round((res or 0) / (1024 * 1024), 2)
    except Exception:
        return 0.0

def get_metrics_count(db: Session) -> int:
    try:
        return db.query(models.Metric).count()
    except Exception:
        return 0

def get_disconnects_count(db: Session) -> int:
    try:
        return db.query(models.DisconnectEvent).count()
    except Exception:
        return 0

def get_config(db: Session, key: str, default: str = "") -> str:
    cfg = db.query(models.SystemConfig).filter_by(key=key).first()
    return cfg.value if cfg else default

def set_config(db: Session, key: str, value: str):
    cfg = db.query(models.SystemConfig).filter_by(key=key).first()
    if cfg:
        cfg.value = value
    else:
        cfg = models.SystemConfig(key=key, value=value)
        db.add(cfg)
    db.commit()
