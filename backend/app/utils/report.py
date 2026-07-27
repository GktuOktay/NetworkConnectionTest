"""PDF report with Unicode (Turkish) fonts."""
from __future__ import annotations

import io
import os
from datetime import datetime
from functools import lru_cache

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


@lru_cache(maxsize=1)
def _register_unicode_fonts() -> tuple[str, str]:
    """Register DejaVu (or fallback) for Turkish glyphs. Returns (regular, bold)."""
    candidates = [
        (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ),
        (
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ),
        (
            os.path.join(os.path.dirname(__file__), "..", "fonts", "DejaVuSans.ttf"),
            os.path.join(os.path.dirname(__file__), "..", "fonts", "DejaVuSans-Bold.ttf"),
        ),
        # macOS common installs
        ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/System/Library/Fonts/Supplemental/Arial Unicode.ttf"),
    ]

    for regular, bold in candidates:
        if os.path.isfile(regular):
            try:
                pdfmetrics.registerFont(TTFont("NC-Sans", regular))
                bold_path = bold if os.path.isfile(bold) else regular
                pdfmetrics.registerFont(TTFont("NC-Sans-Bold", bold_path))
                return "NC-Sans", "NC-Sans-Bold"
            except Exception:
                continue

    # Last resort (no Turkish glyphs) — still builds a PDF
    return "Helvetica", "Helvetica-Bold"


def _copy(lang: str) -> dict:
    if lang == "en":
        return {
            "title": "Internet Connection Monitoring Report",
            "created": "Generated at",
            "summary": "1. Summary Statistics",
            "summary_body": "The table below summarizes ping, packet loss, and disconnect metrics for the monitoring period.",
            "metric": "Metric",
            "value": "Value",
            "total_pings": "Total measurements",
            "avg_latency": "Average latency (ping)",
            "max_latency": "Maximum latency",
            "avg_jitter": "Average jitter",
            "packet_loss": "Packet loss rate",
            "total_disconnects": "Total disconnect events",
            "total_downtime": "Total downtime",
            "seconds": "s",
            "disconnects": "2. Recent Disconnect Events",
            "no_disconnects": "No disconnects were detected during the monitoring period.",
            "started": "Started at",
            "ended": "Ended at",
            "duration": "Duration (s)",
            "in_progress": "In progress",
            "disconnects_note": "* Showing the latest 10 of {n} disconnect events.",
            "speedtests": "3. Recent Speed Tests",
            "no_speedtests": "No speed test data available.",
            "time": "Time",
            "download": "Download (Mbps)",
            "upload": "Upload (Mbps)",
            "ping": "Ping (ms)",
            "network": "Network",
        }
    return {
        "title": "İnternet Bağlantı İzleme ve Analiz Raporu",
        "created": "Oluşturulma Tarihi",
        "summary": "1. Özet İstatistikler",
        "summary_body": "Aşağıdaki tablo, izleme periyodu boyunca toplanan ping, paket kaybı ve bağlantı durumu özetlerini göstermektedir.",
        "metric": "Metrik",
        "value": "Değer",
        "total_pings": "Toplam Ölçüm Sayısı",
        "avg_latency": "Ortalama Gecikme (Ping)",
        "max_latency": "Maksimum Gecikme",
        "avg_jitter": "Ortalama Jitter",
        "packet_loss": "Paket Kaybı Oranı",
        "total_disconnects": "Toplam Kopma Olayı",
        "total_downtime": "Toplam Kesinti Süresi",
        "seconds": "sn",
        "disconnects": "2. Son Kopma Olayları",
        "no_disconnects": "İzleme süresi boyunca herhangi bir kesinti tespit edilmemiştir.",
        "started": "Başlangıç Zamanı",
        "ended": "Bitiş Zamanı",
        "duration": "Süre (sn)",
        "in_progress": "Devam Ediyor",
        "disconnects_note": "* Toplam {n} kopma olayından son 10 tanesi gösterilmiştir.",
        "speedtests": "3. Son Hız Testleri",
        "no_speedtests": "Hız testi verisi bulunmamaktadır.",
        "time": "Zaman",
        "download": "İndirme (Mbps)",
        "upload": "Yükleme (Mbps)",
        "ping": "Ping (ms)",
        "network": "Ağ",
    }


def generate_pdf_report(
    metrics_summary: dict,
    disconnects: list,
    speedtests: list,
    lang: str = "tr",
) -> bytes:
    lang = "en" if lang == "en" else "tr"
    t = _copy(lang)
    font, font_bold = _register_unicode_fonts()

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=15,
    )
    h2_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#0F172A"),
        spaceBefore=15,
        spaceAfter=10,
    )
    body_style = ParagraphStyle(
        "BodyTextCustom",
        parent=styles["Normal"],
        fontName=font,
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#334155"),
    )
    bold_body = ParagraphStyle(
        "BoldBodyText",
        parent=body_style,
        fontName=font_bold,
    )

    story = []
    story.append(Paragraph(t["title"], title_style))
    story.append(
        Paragraph(
            f"{t['created']}: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
            body_style,
        )
    )
    story.append(Spacer(1, 15))

    story.append(Paragraph(t["summary"], h2_style))
    story.append(Paragraph(t["summary_body"], body_style))
    story.append(Spacer(1, 10))

    summary_data = [
        [Paragraph(t["metric"], bold_body), Paragraph(t["value"], bold_body)],
        [Paragraph(t["total_pings"], body_style), Paragraph(str(metrics_summary.get("total_pings", 0)), body_style)],
        [
            Paragraph(t["avg_latency"], body_style),
            Paragraph(f"{metrics_summary.get('avg_latency', 0):.2f} ms", body_style),
        ],
        [
            Paragraph(t["max_latency"], body_style),
            Paragraph(f"{metrics_summary.get('max_latency', 0):.2f} ms", body_style),
        ],
        [
            Paragraph(t["avg_jitter"], body_style),
            Paragraph(f"{metrics_summary.get('avg_jitter', 0):.2f} ms", body_style),
        ],
        [
            Paragraph(t["packet_loss"], body_style),
            Paragraph(f"%{metrics_summary.get('packet_loss_pct', 0):.2f}", body_style),
        ],
        [Paragraph(t["total_disconnects"], body_style), Paragraph(str(len(disconnects)), body_style)],
        [
            Paragraph(t["total_downtime"], body_style),
            Paragraph(f"{metrics_summary.get('total_disconnect_duration', 0)} {t['seconds']}", body_style),
        ],
    ]

    t_summary = Table(summary_data, colWidths=[260, 220])
    t_summary.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(t_summary)
    story.append(Spacer(1, 15))

    story.append(Paragraph(t["disconnects"], h2_style))
    if not disconnects:
        story.append(Paragraph(t["no_disconnects"], body_style))
    else:
        disc_table_data = [
            [
                Paragraph(t["started"], bold_body),
                Paragraph(t["ended"], bold_body),
                Paragraph(t["duration"], bold_body),
                Paragraph(t["network"], bold_body),
            ]
        ]
        for d in disconnects[:10]:
            ended = d.ended_at.strftime("%d.%m.%Y %H:%M:%S") if d.ended_at else t["in_progress"]
            duration = str(d.duration_seconds) if d.duration_seconds is not None else "-"
            network = getattr(d, "network_name", None) or "-"
            disc_table_data.append(
                [
                    Paragraph(d.started_at.strftime("%d.%m.%Y %H:%M:%S"), body_style),
                    Paragraph(ended, body_style),
                    Paragraph(duration, body_style),
                    Paragraph(str(network), body_style),
                ]
            )

        t_disc = Table(disc_table_data, colWidths=[130, 130, 70, 150])
        t_disc.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(t_disc)
        if len(disconnects) > 10:
            story.append(Spacer(1, 5))
            story.append(Paragraph(t["disconnects_note"].format(n=len(disconnects)), body_style))

    story.append(Spacer(1, 15))
    story.append(Paragraph(t["speedtests"], h2_style))
    if not speedtests:
        story.append(Paragraph(t["no_speedtests"], body_style))
    else:
        speed_table_data = [
            [
                Paragraph(t["time"], bold_body),
                Paragraph(t["download"], bold_body),
                Paragraph(t["upload"], bold_body),
                Paragraph(t["ping"], bold_body),
                Paragraph(t["network"], bold_body),
            ]
        ]
        for s in speedtests[:10]:
            network = getattr(s, "network_name", None) or "-"
            speed_table_data.append(
                [
                    Paragraph(s.timestamp.strftime("%d.%m.%Y %H:%M:%S"), body_style),
                    Paragraph(f"{s.download_mbps:.2f}", body_style),
                    Paragraph(f"{s.upload_mbps:.2f}", body_style),
                    Paragraph(f"{s.ping_ms:.1f}", body_style),
                    Paragraph(str(network), body_style),
                ]
            )
        t_speed = Table(speed_table_data, colWidths=[110, 90, 90, 70, 120])
        t_speed.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F1F5F9")),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ]
            )
        )
        story.append(t_speed)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
