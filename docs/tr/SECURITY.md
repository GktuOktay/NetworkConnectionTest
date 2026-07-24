# Güvenlik ve gizlilik

Bu proje **evinizde / güvendiğiniz bir makinede yerel izleme** için tasarlanmıştır. Varsayılan yapılandırma internete açık bir sunucu için uygun **değildir**.

**English:** [../en/SECURITY.md](../en/SECURITY.md)

---

## Varsayılan kimlik bilgileri (uyarı)

| Ne | Varsayılan | Nerede |
|---|---|---|
| PostgreSQL kullanıcı / şifre | `postgres` / `postgres` | `docker-compose.yml`, `.env.example` |
| Collector → API anahtarı | `dev-api-key` | `collector/collector.py`, `backend/app/main.py`, compose |
| Dashboard API (GET) | **Auth yok** | `/api/metrics/*`, `/api/disconnects`, rapor vb. |
| CORS | `allow_origins=["*"]` | `backend/app/main.py` |

Ayrıca:

- `docker-compose` içindeki `API_KEY` ortam değişkeni tanımlanmıştır; ancak **`main.py` anahtarı şu an sabit kodludur** (`"dev-api-key"`). Compose’da değiştirmek tek başına auth’u değiştirmez.
- Collector ortam değişkeni okumaz; anahtar kod / yerel SQLite config’tedir.

---

## Repoya asla koymayın

`.gitignore` şunları dışlar (yine de commit öncesi kontrol edin):

- `collector/collector.db` — ping, kopma, hız, **Wi‑Fi SSID** geçmişi  
- `collector/*.log` — makine yolları ve çalışma logları içerebilir  
- `.env` — gerçek şifreler  
- `frontend/node_modules/`

```bash
git status
# collector.db / *.log / .env görünmemeli
```

---

## Çalışma zamanında toplanan kişisel / yerel veri

| Veri | Risk |
|---|---|
| Wi‑Fi SSID (`network_name`) | Ev ağı adınız DB ve raporda görünebilir |
| Traceroute hop’ları | Ağ topolojisi ipucu |
| Hız / latency zaman serisi | Kullanım alışkanlığı deseni |
| Log dosyalarındaki mutlak yollar | Kullanıcı adı / home path (örn. `/Users/…`) |

Açık kaynak arşivine **runtime DB veya log** koymayın. PDF raporu paylaşırken SSID’yi sansürlemek isteyebilirsiniz.

---

## Dışarı açmadan önce (zorunlu checklist)

Portları (`3000`, `8000`, `5432`) internete veya güvensiz LAN’a açmayı planlıyorsanız:

1. Güçlü `POSTGRES_PASSWORD` ve benzersiz `API_KEY` kullanın (ve kodda da aynı anahtarı güncelleyin).  
2. Dashboard GET’lerine auth ekleyin veya ters proxy + temel kimlik doğrulama koyun.  
3. CORS’u daraltın.  
4. Postgres’i host’a bind etmeyin; yalnızca Docker ağı içinden erişin.  
5. HTTPS / reverse proxy kullanın.

Bu adımlar uygulanmadan public deploy **önerilmez**.

---

## Lisans ve sorumluluk

Yazılım [MIT](../../LICENSE) ile sunulur; ölçümlerin operatör nezdinde kanıt değeri yerel yasalara ve ISP süreçlerine bağlıdır. Yazarlar, yanlış yapılandırmadan doğan veri sızıntılarından sorumlu tutulamaz.
