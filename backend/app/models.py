from sqlalchemy import Column, String, Float, Boolean, DateTime, Integer, Text, JSON, BigInteger
from app.database import Base

class Metric(Base):
    __tablename__ = "metrics"

    timestamp = Column(DateTime(timezone=True), primary_key=True)
    target = Column(String, primary_key=True)
    latency_ms = Column(Float, nullable=True)
    packet_lost = Column(Boolean, default=False, nullable=False)
    jitter_ms = Column(Float, nullable=True)
    network_name = Column(String, nullable=True)

class DisconnectEvent(Base):
    __tablename__ = "disconnect_events"

    id = Column(Integer, primary_key=True, index=True)
    started_at = Column(DateTime(timezone=True), nullable=False)
    ended_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    traceroute_snapshot = Column(Text, nullable=True)
    network_name = Column(String, nullable=True)

class Speedtest(Base):
    __tablename__ = "speedtests"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    download_mbps = Column(Float, nullable=False)
    upload_mbps = Column(Float, nullable=False)
    ping_ms = Column(Float, nullable=False)
    server_name = Column(String, nullable=True)
    network_name = Column(String, nullable=True)

class DnsMetric(Base):
    __tablename__ = "dns_metrics"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False)
    domain = Column(String, nullable=False)
    resolve_time_ms = Column(Float, nullable=True)
    success = Column(Boolean, default=False, nullable=False)

class SystemConfig(Base):
    __tablename__ = "system_config"

    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
