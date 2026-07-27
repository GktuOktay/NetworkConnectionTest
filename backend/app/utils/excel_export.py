"""Excel (.xlsx) export with multiple sheets for full dataset."""
from __future__ import annotations

import io
from datetime import datetime
from typing import Iterable, Optional

from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter


def _fmt(dt: Optional[datetime]) -> str:
    if not dt:
        return ""
    if getattr(dt, "tzinfo", None):
        return dt.strftime("%Y-%m-%d %H:%M:%S %Z")
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _autosize(ws, max_width: int = 48):
    for col in ws.columns:
        letter = get_column_letter(col[0].column)
        length = 0
        for cell in col[:200]:
            length = max(length, len(str(cell.value)) if cell.value is not None else 0)
        ws.column_dimensions[letter].width = min(max(length + 2, 12), max_width)


def generate_excel_export(
    *,
    metrics_summary: dict,
    metrics: Iterable,
    disconnects: Iterable,
    speedtests: Iterable,
    dns_rows: Iterable,
    lang: str = "tr",
) -> bytes:
    lang = "en" if lang == "en" else "tr"
    wb = Workbook()

    if lang == "en":
        names = {
            "summary": "Summary",
            "ping": "Ping",
            "disconnects": "Disconnects",
            "speed": "Speedtests",
            "dns": "DNS",
        }
        headers = {
            "summary_k": "Metric",
            "summary_v": "Value",
            "ping": ["timestamp", "target", "latency_ms", "packet_lost", "jitter_ms", "network_name"],
            "disc": ["id", "started_at", "ended_at", "duration_seconds", "network_name", "traceroute_snapshot"],
            "speed": ["id", "timestamp", "download_mbps", "upload_mbps", "ping_ms", "server_name", "network_name"],
            "dns": ["id", "timestamp", "domain", "resolve_time_ms", "success"],
        }
        summary_labels = [
            ("total_pings", "Total ping records"),
            ("avg_latency", "Average latency (ms)"),
            ("max_latency", "Max latency (ms)"),
            ("avg_jitter", "Average jitter (ms)"),
            ("packet_loss_pct", "Packet loss (%)"),
            ("total_disconnect_duration", "Total disconnect duration (s)"),
            ("disconnect_count", "Disconnect count"),
            ("speedtest_count", "Speedtest count"),
            ("dns_count", "DNS measurement count"),
            ("exported_at", "Exported at"),
        ]
    else:
        names = {
            "summary": "Özet",
            "ping": "Ping",
            "disconnects": "Kopmalar",
            "speed": "Hız_Testleri",
            "dns": "DNS",
        }
        headers = {
            "summary_k": "Metrik",
            "summary_v": "Değer",
            "ping": ["timestamp", "target", "latency_ms", "packet_lost", "jitter_ms", "network_name"],
            "disc": ["id", "started_at", "ended_at", "duration_seconds", "network_name", "traceroute_snapshot"],
            "speed": ["id", "timestamp", "download_mbps", "upload_mbps", "ping_ms", "server_name", "network_name"],
            "dns": ["id", "timestamp", "domain", "resolve_time_ms", "success"],
        }
        summary_labels = [
            ("total_pings", "Toplam ping kaydı"),
            ("avg_latency", "Ortalama gecikme (ms)"),
            ("max_latency", "Maksimum gecikme (ms)"),
            ("avg_jitter", "Ortalama jitter (ms)"),
            ("packet_loss_pct", "Paket kaybı (%)"),
            ("total_disconnect_duration", "Toplam kopma süresi (sn)"),
            ("disconnect_count", "Kopma sayısı"),
            ("speedtest_count", "Hız testi sayısı"),
            ("dns_count", "DNS ölçüm sayısı"),
            ("exported_at", "Dışa aktarım zamanı"),
        ]

    # --- Summary ---
    ws = wb.active
    ws.title = names["summary"]
    ws.append([headers["summary_k"], headers["summary_v"]])
    for cell in ws[1]:
        cell.font = Font(bold=True)

    disc_list = list(disconnects)
    speed_list = list(speedtests)
    dns_list = list(dns_rows)
    metrics_list = list(metrics)

    values = {
        **metrics_summary,
        "disconnect_count": len(disc_list),
        "speedtest_count": len(speed_list),
        "dns_count": len(dns_list),
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    for key, label in summary_labels:
        val = values.get(key, "")
        if isinstance(val, float):
            val = round(val, 4)
        ws.append([label, val])
    _autosize(ws)

    # --- Ping ---
    ws_ping = wb.create_sheet(names["ping"])
    ws_ping.append(headers["ping"])
    for cell in ws_ping[1]:
        cell.font = Font(bold=True)
    for m in metrics_list:
        ws_ping.append(
            [
                _fmt(m.timestamp),
                m.target,
                m.latency_ms,
                bool(m.packet_lost),
                m.jitter_ms,
                m.network_name or "",
            ]
        )
    _autosize(ws_ping)

    # --- Disconnects ---
    ws_d = wb.create_sheet(names["disconnects"])
    ws_d.append(headers["disc"])
    for cell in ws_d[1]:
        cell.font = Font(bold=True)
    for d in disc_list:
        ws_d.append(
            [
                d.id,
                _fmt(d.started_at),
                _fmt(d.ended_at),
                d.duration_seconds,
                d.network_name or "",
                (d.traceroute_snapshot or "")[:32000],
            ]
        )
    _autosize(ws_d)

    # --- Speedtests ---
    ws_s = wb.create_sheet(names["speed"])
    ws_s.append(headers["speed"])
    for cell in ws_s[1]:
        cell.font = Font(bold=True)
    for s in speed_list:
        ws_s.append(
            [
                s.id,
                _fmt(s.timestamp),
                s.download_mbps,
                s.upload_mbps,
                s.ping_ms,
                s.server_name or "",
                s.network_name or "",
            ]
        )
    _autosize(ws_s)

    # --- DNS ---
    ws_dns = wb.create_sheet(names["dns"])
    ws_dns.append(headers["dns"])
    for cell in ws_dns[1]:
        cell.font = Font(bold=True)
    for row in dns_list:
        ws_dns.append(
            [
                row.id,
                _fmt(row.timestamp),
                row.domain,
                row.resolve_time_ms,
                bool(row.success),
            ]
        )
    _autosize(ws_dns)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf.getvalue()
