import io
from datetime import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

def generate_pdf_report(metrics_summary: dict, disconnects: list, speedtests: list) -> bytes:
    buffer = io.BytesIO()
    
    # 1. Document Setup
    doc = SimpleDocTemplate(
        buffer, 
        pagesize=letter,
        rightMargin=40, leftMargin=40, 
        topMargin=40, bottomMargin=40
    )
    
    styles = getSampleStyleSheet()
    
    # Custom styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#1E293B'),
        spaceAfter=15
    )
    
    h2_style = ParagraphStyle(
        'SectionHeader',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=14,
        leading=18,
        textColor=colors.HexColor('#0F172A'),
        spaceBefore=15,
        spaceAfter=10
    )
    
    body_style = ParagraphStyle(
        'BodyTextCustom',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#334155')
    )
    
    bold_body = ParagraphStyle(
        'BoldBodyText',
        parent=body_style,
        fontName='Helvetica-Bold'
    )

    story = []
    
    # Title
    story.append(Paragraph("İnternet Bağlantı İzleme ve Analiz Raporu", title_style))
    story.append(Paragraph(f"Oluşturulma Tarihi: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}", body_style))
    story.append(Spacer(1, 15))
    
    # Executive Summary Section
    story.append(Paragraph("1. Özet İstatistikler", h2_style))
    story.append(Paragraph(
        "Aşağıdaki tablo, izleme periyodu boyunca toplanan ping, paket kaybı ve bağlantı durumu özetlerini göstermektedir.",
        body_style
    ))
    story.append(Spacer(1, 10))
    
    summary_data = [
        [Paragraph("Metrik", bold_body), Paragraph("Değer", bold_body)],
        [Paragraph("Toplam Ölçüm Sayısı", body_style), Paragraph(str(metrics_summary.get("total_pings", 0)), body_style)],
        [Paragraph("Ortalama Gecikme (Ping)", body_style), Paragraph(f"{metrics_summary.get('avg_latency', 0):.2f} ms", body_style)],
        [Paragraph("Maksimum Gecikme", body_style), Paragraph(f"{metrics_summary.get('max_latency', 0):.2f} ms", body_style)],
        [Paragraph("Ortalama Jitter", body_style), Paragraph(f"{metrics_summary.get('avg_jitter', 0):.2f} ms", body_style)],
        [Paragraph("Paket Kaybı Oranı", body_style), Paragraph(f"%{metrics_summary.get('packet_loss_pct', 0):.2f}", body_style)],
        [Paragraph("Toplam Kopma Olayı", body_style), Paragraph(str(len(disconnects)), body_style)],
        [Paragraph("Toplam Kesinti Süresi", body_style), Paragraph(f"{metrics_summary.get('total_disconnect_duration', 0)} sn", body_style)],
    ]
    
    t_summary = Table(summary_data, colWidths=[250, 250])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F1F5F9')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#0F172A')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('TOPPADDING', (0,0), (-1,0), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ('TOPPADDING', (0,1), (-1,-1), 6),
        ('BOTTOMPADDING', (0,1), (-1,-1), 6),
    ]))
    story.append(t_summary)
    story.append(Spacer(1, 15))
    
    # Disconnect Events Section
    story.append(Paragraph("2. Son Kopma Olayları", h2_style))
    if not disconnects:
        story.append(Paragraph("İzleme süresi boyunca herhangi bir kesinti tespit edilmemiştir.", body_style))
    else:
        disc_table_data = [
            [
                Paragraph("Başlangıç Zamanı", bold_body), 
                Paragraph("Bitiş Zamanı", bold_body), 
                Paragraph("Süre (sn)", bold_body)
            ]
        ]
        for d in disconnects[:10]:  # Limit to last 10 in PDF summary to avoid overflow
            ended = d.ended_at.strftime('%d.%m.%Y %H:%M:%S') if d.ended_at else "Devam Ediyor"
            duration = str(d.duration_seconds) if d.duration_seconds is not None else "-"
            disc_table_data.append([
                Paragraph(d.started_at.strftime('%d.%m.%Y %H:%M:%S'), body_style),
                Paragraph(ended, body_style),
                Paragraph(duration, body_style)
            ])
            
        t_disc = Table(disc_table_data, colWidths=[200, 200, 100])
        t_disc.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F1F5F9')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('TOPPADDING', (0,0), (-1,0), 6),
            ('BOTTOMPADDING', (0,0), (-1,0), 6),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ]))
        story.append(t_disc)
        if len(disconnects) > 10:
            story.append(Spacer(1, 5))
            story.append(Paragraph(f"* Toplam {len(disconnects)} kopma olayından son 10 tanesi gösterilmiştir.", body_style))
            
    story.append(Spacer(1, 15))
    
    # Speedtest Section
    story.append(Paragraph("3. Son Hız Testleri", h2_style))
    if not speedtests:
        story.append(Paragraph("Hız testi verisi bulunmamaktadır.", body_style))
    else:
        speed_table_data = [
            [
                Paragraph("Zaman", bold_body), 
                Paragraph("İndirme (Mbps)", bold_body), 
                Paragraph("Yükleme (Mbps)", bold_body), 
                Paragraph("Ping (ms)", bold_body)
            ]
        ]
        for s in speedtests[:10]:
            speed_table_data.append([
                Paragraph(s.timestamp.strftime('%d.%m.%Y %H:%M:%S'), body_style),
                Paragraph(f"{s.download_mbps:.2f}", body_style),
                Paragraph(f"{s.upload_mbps:.2f}", body_style),
                Paragraph(f"{s.ping_ms:.1f}", body_style)
            ])
        t_speed = Table(speed_table_data, colWidths=[150, 120, 120, 110])
        t_speed.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#F1F5F9')),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#CBD5E1')),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F8FAFC')]),
        ]))
        story.append(t_speed)
        
    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
