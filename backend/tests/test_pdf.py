from openpyxl import load_workbook

from app.utils.excel_export import generate_excel_export
from app.utils.report import generate_pdf_report


class _Obj:
    def __init__(self, **kwargs):
        for k, v in kwargs.items():
            setattr(self, k, v)


def test_generate_pdf_report_bytes_turkish():
    summary = {
        "total_pings": 10,
        "avg_latency": 20.5,
        "max_latency": 80.0,
        "avg_jitter": 2.1,
        "packet_loss_pct": 1.5,
        "total_disconnect_duration": 12,
    }
    pdf = generate_pdf_report(summary, disconnects=[], speedtests=[], lang="tr")
    assert isinstance(pdf, (bytes, bytearray))
    assert pdf[:4] == b"%PDF"
    assert len(pdf) > 100


def test_generate_excel_has_sheets():
    from datetime import datetime, timezone

    summary = {
        "total_pings": 1,
        "avg_latency": 10.0,
        "max_latency": 10.0,
        "avg_jitter": 1.0,
        "packet_loss_pct": 0.0,
        "total_disconnect_duration": 0,
    }
    metrics = [
        _Obj(
            timestamp=datetime.now(timezone.utc),
            target="8.8.8.8",
            latency_ms=12.0,
            packet_lost=False,
            jitter_ms=0.5,
            network_name="WiFi: Ev",
        )
    ]
    xlsx = generate_excel_export(
        metrics_summary=summary,
        metrics=metrics,
        disconnects=[],
        speedtests=[],
        dns_rows=[],
        lang="tr",
    )
    assert xlsx[:2] == b"PK"
    wb = load_workbook(filename=__import__("io").BytesIO(xlsx))
    assert "Özet" in wb.sheetnames
    assert "Ping" in wb.sheetnames
    assert "Kopmalar" in wb.sheetnames
    assert "Hız_Testleri" in wb.sheetnames
    assert "DNS" in wb.sheetnames


def test_report_endpoint_returns_pdf(client, auth_headers, sample_metric):
    client.post("/api/metrics/bulk", json=[sample_metric], headers=auth_headers)
    res = client.get("/api/report/generate?lang=tr")
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/pdf")
    assert res.content[:4] == b"%PDF"


def test_excel_endpoint_returns_xlsx(client, auth_headers, sample_metric):
    client.post("/api/metrics/bulk", json=[sample_metric], headers=auth_headers)
    res = client.get("/api/report/excel?lang=tr")
    assert res.status_code == 200
    assert "spreadsheetml" in res.headers["content-type"]
    assert res.content[:2] == b"PK"
