from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List, Dict, Any

class MetricBase(BaseModel):
    timestamp: datetime
    target: str
    latency_ms: Optional[float] = None
    packet_lost: bool
    jitter_ms: Optional[float] = None
    network_name: Optional[str] = None

class MetricCreate(MetricBase):
    pass

class MetricOut(MetricBase):
    class Config:
        from_attributes = True

class DisconnectEventBase(BaseModel):
    started_at: datetime
    ended_at: Optional[datetime] = None
    duration_seconds: Optional[int] = None
    traceroute_snapshot: Optional[str] = None
    network_name: Optional[str] = None

class DisconnectEventCreate(DisconnectEventBase):
    pass

class DisconnectEventOut(DisconnectEventBase):
    id: int
    class Config:
        from_attributes = True

class SpeedtestBase(BaseModel):
    timestamp: datetime
    download_mbps: float
    upload_mbps: float
    ping_ms: float
    server_name: Optional[str] = None
    network_name: Optional[str] = None

class SpeedtestCreate(SpeedtestBase):
    pass

class SpeedtestOut(SpeedtestBase):
    id: int
    class Config:
        from_attributes = True

class DnsMetricBase(BaseModel):
    timestamp: datetime
    domain: str
    resolve_time_ms: Optional[float] = None
    success: bool

class DnsMetricCreate(DnsMetricBase):
    pass

class DnsMetricOut(DnsMetricBase):
    id: int
    class Config:
        from_attributes = True

class SystemConfigBase(BaseModel):
    key: str
    value: str

class SystemConfigCreate(SystemConfigBase):
    pass

class SystemConfigOut(SystemConfigBase):
    class Config:
        from_attributes = True

class SystemStatusOut(BaseModel):
    collector_connected: bool
    last_heartbeat: Optional[datetime] = None
    db_connected: bool
    total_ping_records: int
    total_disconnects: int
    db_size_mb: float
    version: str
    current_network: Optional[str] = None
    measuring: bool = True
    pause_reason: Optional[str] = None
