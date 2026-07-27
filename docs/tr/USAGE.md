# Kullanım kılavuzu

Panel adresi: **http://localhost:3000**

Dil: başlıktaki **TR | EN** ( `localStorage` anahtarı `netconnection.lang`). Varsayılan Türkçe.

Sekmeler:

1. Dashboard  
2. Kopma Olayları  
3. Hız Testleri  
4. Sistem Ayarları  

**English:** [../en/USAGE.md](../en/USAGE.md)

---

## 1. Dashboard

- **Collector durumu:** Son heartbeat &lt; ~15 sn ise çevrimiçi kabul edilir.
- **Ağ adı:** Mümkünse Wi‑Fi SSID (`WiFi: …`) gösterilir.
- **Latency / jitter grafikleri:** `minutely` · `hourly` · `daily` · `weekly` dönemleri.
- **Günlük timeline:** Seçilen güne göre saatlik özet.
- **PDF rapor:** Unicode font’lu operatör raporu (`?lang=tr|en`).
- **Excel aktarım:** Tüm ham veri, çok sayfalı `.xlsx` (Özet, Ping, Kopmalar, Hız_Testleri, DNS).

İlk kurulumda grafikler boş olabilir; collector birkaç dakika veri yazana kadar bekleyin.

---

## 2. Kopma olayları

Ardışık başarısız ping eşiği aşılınca (varsayılan **3**) bir **disconnect** kaydı oluşur.

- Başlangıç / süre  
- O anki ağ adı  
- Genişletilebilir **traceroute** anlık görüntüsü (sorunun ev içi mi yoksa üst hop’larda mı olduğunu ayırt etmek için)

Traceroute, kopma anında varsayılan hedefe (`8.8.8.8`) alınır.

---

## 3. Hız testleri

Collector periyodik olarak `speedtest-cli` çalıştırır (varsayılan **30 dakika**).

- İndirme / yükleme (Mbps) ve ping  
- Sunucu adı  
- Geçmiş tablo + grafik  

İlk test uzun sürebilir; arka planda çalışır, UI’yi bloklamaz.

---

## 4. Sistem ayarları

Ayarlar backend’deki `/api/system/config` üzerinden saklanır; collector periyodik olarak çeker.

| Ayar | Anlamı | Tipik değer |
|---|---|---|
| Taahhüt edilen hız | Raporda referans Mbps | örn. `100` |
| Ping hedefleri | ICMP hedefleri | `8.8.8.8`, `1.1.1.1` |
| Ping aralığı | Saniye | `3` |
| Speedtest aralığı | Saniye | `1800` |
| Kopma eşiği | Ardışık başarısız tur | `3` |
| Collector aktif | Global başlat / durdur | açık / kapalı |
| Ağ filtre modu | `all` · `allowlist` · `denylist` | `all` |
| Ağ listesi | SSID / ağ adları | örn. `WiFi: Ev` |

**Ağ kuralları:** geçmiş veri silinmez. Eşleşmeyen ağda yalnızca *yeni* ölçüm durur; heartbeat devam eder. Tekrar izin verilen ağa dönünce (veya kuralı değiştirince) ölçüm sürer. Global duraklatma için başlıktaki **Durdur/Başlat**.

Her yeni tarayıcı oturumunda, algılanan ağ doğrulanıp taramanın başlatılıp başlatılmayacağı sorulur.

Kaydettikten sonra collector’ın bir sonraki sync döngüsünde (birkaç saniye–onlarca saniye) uygulanmasını bekleyin.

> Collector kaynak kodundaki varsayılanlar (`collector/collector.py`) yalnızca ilk kurulum / yerel SQLite için geçerlidir. Kalıcı tercihleri panelden yönetin.

---

## Rapor (operatör)

Dashboard’daki PDF:

- Özet metrikler ve taahhüt edilen hız karşılaştırması  
- Kopma / süre bilgileri  
- Grafik ve tablo özetleri (rapor motoru: ReportLab)

Raporu indirmeden önce birkaç gün veri biriktirmek kanıt kalitesini artırır.

---

## Collector davranışı (özet)

| Metrik | Sıklık (varsayılan) |
|---|---|
| Ping / jitter / kayıp | ~3 sn (kopmada ~1 sn) |
| DNS çözümleme | ~5 dk (`google.com`, `cloudflare.com`, `amazon.com`) |
| Speedtest | ~30 dk |
| Backend sync | ~10 sn |
| Yerel buffer | `collector/collector.db` (offline-first, ~7 gün) |

İnternet koptuğunda ölçümler SQLite’a yazılır; bağlantı gelince backend’e toplu gönderilir.

---

## API’yi elle denemek

```bash
curl -s http://localhost:8000/api/system/status | jq
curl -s http://localhost:8000/api/system/config | jq

curl -s -X POST http://localhost:8000/api/metrics/bulk \
  -H "Authorization: Bearer dev-api-key" \
  -H "Content-Type: application/json" \
  -d '[]'
```

Dashboard GET endpoint’leri şu an kimlik doğrulamasızdır — yalnızca güvendiğiniz yerel ağda kullanın.

---

## Sık karşılaşılan durumlar

| Belirti | Ne yapmalı |
|---|---|
| Panel açılmıyor | `docker compose ps` / `docker compose logs frontend` |
| Collector offline | Servisi kontrol et; `python3 collector/collector.py` ile ön planda dene |
| Grafik boş | Birkaç dakika bekle; ping hedeflerinin erişilebilir olduğundan emin ol |
| Speedtest yok | `python -m speedtest --json` host’ta çalışıyor mu bak |
| Windows’ta servis yok | NSSM ile kaydet — [SETUP.md](SETUP.md#windows) |
| API 401 on POST | Anahtar `dev-api-key` ile eşleşmeli (`Authorization: Bearer …`) |

---

## Geliştirici notları

- Frontend API adresi kodda sabit: `http://localhost:8000` (`frontend/src/App.tsx`).
- Collector da varsayılan `BACKEND_URL` / `API_KEY` değerlerini kod + yerel SQLite’ta tutar; ortam değişkeni okumaz.
- Mimari plan (tasarım notları): kökteki `internet-izleme-sistemi-proje-plani.md` — bazı maddeler henüz koda yansımamış olabilir.
