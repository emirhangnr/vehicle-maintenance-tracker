# Mimari ve Veri Modeli

Bu doküman, Araç Bakım Takip Sistemi'nin (sürüm 1.0.0) şu yönlerini açıklar:
- katmanlı mimari
- veri modeli
- doğrulama kuralları
- HTTP uç noktaları
- dağıtım hattı (Docker, CI/CD, Render)
- izleme

Fonksiyonel gereksinimler için bkz. [README](../README.md#fonksiyonel-gereksinimler).

## 1. Genel Bakış

Uygulama tek bir FastAPI servisidir. Arayüz sunucu tarafında Jinja2 şablonlarıyla üretilir; ayrı bir
frontend uygulaması yoktur.

Veritabanına SQLAlchemy üzerinden erişilir. Böylece aynı kod, veritabanına özgü SQL olmadan çalışır:
- yerelde ve CI'da SQLite ile
- CI'da ayrıca PostgreSQL ile
- bulutta Neon PostgreSQL ile

```mermaid
flowchart LR
    U[Tarayıcı] -->|HTTP| R[Routers<br/>FastAPI]
    R --> V[Schemas<br/>Pydantic doğrulama]
    R --> S[Services<br/>iş mantığı]
    S --> M[Models<br/>SQLAlchemy]
    M --> DB[(SQLite / PostgreSQL)]
    R --> T[Jinja2 şablonları]
```

## 2. Katmanlar

| Katman | Konum | Sorumluluk | Sorumlu olmadığı |
|---|---|---|---|
| Routers | `app/routers/` | HTTP isteğini almak, form verisini şemaya vermek, servisi çağırmak, şablonu render etmek, yönlendirmek | İş kuralı |
| Schemas | `app/schemas/` | Form alanlarının doğrulanması ve normalleştirilmesi (plaka biçimi, sınırlar, Türkçe hata mesajları) | Veritabanı erişimi |
| Services | `app/services/` | İş kuralları: araç ve bakım işlemleri, bakım geçmişi sıralama/filtreleme, hatırlatma hesabı, sağlık kontrolü | HTTP ve HTML |
| Models | `app/models/` | Tablo tanımları ve ilişkiler | İş kuralı |
| Altyapı | `app/config.py`, `app/database.py`, `app/logging_config.py`, `app/main.py` | Ortam değişkenlerinden ayar okuma, veritabanı bağlantısı ve oturum, JSON loglama, istek loglama, 404 sayfası | — |
| Sunum | `app/templates/`, `app/static/` | Jinja2 şablonları, CSS ve modal pencereler için küçük bir JavaScript dosyası | İş kuralı |

**Kural:** İş mantığı yalnızca `services/` katmanında bulunur. Böylece birim testlerinin çoğu HTTP
katmanına ihtiyaç duymadan servis fonksiyonlarını doğrudan test eder.

Hatırlatma hesabı (`compute_reminders`) veritabanına hiç dokunmaz; kayıt listesi ve bugünün tarihini alır.
Bu sayede tarih bağımlı kurallar sabit bir tarihle test edilir.

### Servisler

| Servis | Başlıca fonksiyonlar |
|---|---|
| `vehicle_service` | `list_vehicles`, `get_vehicle`, `create_vehicle`, `update_vehicle`, `delete_vehicle`, `highest_recorded_km` |
| `maintenance_service` | `add_record`, `get_record`, `delete_record`, `history`, `type_options`, `resolve_type`, `split_type` |
| `reminder_service` | `latest_per_type`, `classify`, `compute_reminders`, `get_reminders` |
| `health_service` | `database_is_reachable`, `running_commit`, `check_health` |

### İstek akışı (örnek: bakım kaydı ekleme)

```mermaid
sequenceDiagram
    participant B as Tarayıcı
    participant R as Router
    participant V as MaintenanceIn (şema)
    participant S as maintenance_service
    participant D as Veritabanı
    B->>R: POST /vehicles/{id}/maintenances (form)
    R->>V: Form verisi + aracın güncel km'si
    alt Doğrulama hatası
        V-->>R: Alan bazlı Türkçe hata mesajları
        R-->>B: 400 — sayfa, form açık ve hatalar alanların altında
    else Geçerli
        V-->>R: Doğrulanmış veri
        R->>S: add_record(vehicle, veri)
        S->>S: Bakım km'si araç km'sinden büyükse araç km'sini güncelle
        S->>D: INSERT maintenance_records
        S-->>R: kayıt
        R-->>B: 303 → /vehicles/{id}
    end
```

## 3. Veri Modeli

```mermaid
erDiagram
    VEHICLES ||--o{ MAINTENANCE_RECORDS : "sahiptir"
    VEHICLES {
        int id PK
        string plate UK "Plaka"
        string brand "Marka"
        string model "Model"
        int year "Model yılı"
        int current_km "Güncel km"
        datetime created_at
    }
    MAINTENANCE_RECORDS {
        int id PK
        int vehicle_id FK
        string maintenance_type "Bakım tipi"
        date service_date "Bakım tarihi"
        int odometer_km "Bakım anındaki km"
        decimal cost "Maliyet (TL)"
        text notes "Notlar"
        date next_due_date "Sonraki bakım tarihi"
        int next_due_km "Sonraki bakım km"
        datetime created_at
    }
```

### `vehicles`

| Alan | Tip | Kısıt | Açıklama |
|---|---|---|---|
| `id` | integer | PK | |
| `plate` | varchar(20) | not null, unique | Plaka, `34 ABC 123` biçiminde saklanır |
| `brand` | varchar(50) | not null | Marka |
| `model` | varchar(50) | not null | Model |
| `year` | integer | nullable | Model yılı |
| `current_km` | integer | not null, varsayılan 0 | Güncel kilometre |
| `created_at` | timestamp | not null, veritabanı saatiyle | Kayıt zamanı |

### `maintenance_records`

| Alan | Tip | Kısıt | Açıklama |
|---|---|---|---|
| `id` | integer | PK | |
| `vehicle_id` | integer | FK → `vehicles.id`, cascade delete, index | Ait olduğu araç |
| `maintenance_type` | varchar(50) | not null | Yağ değişimi, lastik, fren vb. |
| `service_date` | date | not null | Bakımın yapıldığı tarih |
| `odometer_km` | integer | nullable | Bakım anındaki kilometre |
| `cost` | numeric(10,2) | nullable | Maliyet (TL) |
| `notes` | text | nullable | Serbest not |
| `next_due_date` | date | nullable | Bir sonraki bakım tarihi |
| `next_due_km` | integer | nullable | Bir sonraki bakım kilometresi |
| `created_at` | timestamp | not null, veritabanı saatiyle | Kayıt zamanı |

**Silme davranışı:** Bir araç silindiğinde bakım kayıtları iki yoldan silinir:
- ORM ilişkisi (`cascade="all, delete-orphan"`)
- yabancı anahtar (`ON DELETE CASCADE`)

Tek bir bakım kaydı da silinebilir. Bu durumda aracın kilometresi geri alınmaz.

**Tablo oluşturma:** Tablolar uygulama başlangıcında `Base.metadata.create_all` ile oluşturulur. Proje
kapsamında şema göç (migration) aracı kullanılmamaktadır.

## 4. Doğrulama Kuralları

Form verisi `app/schemas/` içindeki Pydantic şemalarıyla doğrulanır. Aynı sınırlar şablonlarda HTML
kısıtı olarak da verilir (`pattern`, `min`, `max`, `maxlength`, `required`). Kullanıcı hatayı göndermeden
görür, ama asıl kontrol sunucudadır ve atlanamaz.

| Alan | Kural |
|---|---|
| Plaka | Türkiye plakası: il kodu 01–81, 1–3 harf, harf sayısına göre rakam (1 harf → 4–5, 2 harf → 3–4, 3 harf → 2–3). Boşluklar ve büyük/küçük harf normalleştirilir: `34abc123` → `34 ABC 123`. Plaka benzersizdir. |
| Marka, model | Zorunlu, en fazla 30 karakter; yalnızca harf (Türkçe karakterler dahil), rakam, boşluk ve `- . /` |
| Model yılı | 1950 ile gelecek yıl arası |
| Kilometreler | 0 ile 2.000.000 arası |
| Araç kilometresi (düzenleme) | Kayıtlı bakımlardaki en yüksek kilometrenin altına düşürülemez |
| Bakım tipi | Listeden seçilir (Periyodik bakım, Yağ değişimi, Fren, Lastik, Akü, Triger kayışı, Muayene); "Diğer" seçilirse serbest metin zorunludur |
| Bakım tarihi | Zorunlu, bugünden sonra olamaz |
| Sonraki bakım tarihi | Bakım tarihinden önce olamaz |
| Sonraki bakım kilometresi | Aracın güncel kilometresinden ve bakım anındaki kilometreden büyük olmalı |
| Maliyet | Negatif olamaz |

Doğrulama hatasında sayfa HTTP 400 ile yeniden gösterilir. Form, girilen değerler korunarak açık kalır
ve hata mesajları ilgili alanın altında Türkçe yazılır.

## 5. Hatırlatma Kuralları (F4)

Hatırlatma hesabı `app/services/reminder_service.py` içinde yapılır ve veritabanından bağımsızdır.

1. Her araç ve bakım tipi için yalnızca **en son** (`service_date` en büyük) kayıt dikkate alınır. Yeni bir
   bakım girildiğinde aynı tipteki eski kaydın hatırlatması kendiliğinden düşer.
2. **Geciken:** `next_due_date < bugün` **veya** `current_km ≥ next_due_km`.
3. **Yaklaşan:** geciken değil ve `bugün ≤ next_due_date ≤ bugün + 30 gün`.
4. `next_due_date` ve `next_due_km` alanlarının ikisi de boşsa kayıt hatırlatmaya girmez.
5. Bir bakım kaydı silinirse hatırlatmalar kalan kayıtlardan yeniden hesaplanır.

## 6. HTTP Uç Noktaları

| Metot | Yol | İşlev | Fonksiyon |
|---|---|---|---|
| GET, HEAD | `/` | Panel: yaklaşan ve geciken bakımlar | F4 |
| GET | `/vehicles` | Araç listesi | F1 |
| POST | `/vehicles` | Araç ekle | F1 |
| GET | `/vehicles/{id}` | Araç detayı ve bakım geçmişi (`?sort=desc\|asc`, `?type=...`) | F1, F3 |
| POST | `/vehicles/{id}/edit` | Araç güncelle | F1 |
| POST | `/vehicles/{id}/delete` | Araç sil (bakım kayıtlarıyla birlikte) | F1 |
| POST | `/vehicles/{id}/maintenances` | Bakım kaydı ekle | F2 |
| POST | `/vehicles/{id}/maintenances/{record_id}/delete` | Bakım kaydı sil | F3 |
| GET | `/reminders` | Hatırlatma listesi | F4 |
| GET | `/health` | Sağlık kontrolü (JSON) | İzleme |
| GET | `/docs` | OpenAPI dokümantasyonu (FastAPI otomatik) | — |

HTML formları yalnızca GET ve POST gönderebildiği için güncelleme ve silme işlemleri `POST .../edit` ve
`POST .../delete` yollarıyla yapılır. Başarılı POST işlemlerinden sonra 303 yönlendirmesi döner
(Post/Redirect/Get). İşlem sonucu ise kısa bir bilgi mesajıyla gösterilir.

Ekleme ve düzenleme formları sayfa içi modal pencerelerde (`<dialog>`) açılır. JavaScript kapalı olsa
da formlar normal POST isteği olarak çalışır.

**Bulunamayan kayıtlar:** Olmayan bir araç, başka araca ait bir bakım kaydı ya da olmayan bir yol 404 döner.
- Tarayıcılara (istek `Accept: text/html` içeriyorsa) Türkçe bir hata sayfası gösterilir.
- Diğer istemcilere FastAPI'nin standart JSON yanıtı döner.

`HEAD /` desteği, Render'ın ve benzeri izleme araçlarının ana sayfayı yoklayabilmesi içindir.

## 7. Yapılandırma

Tüm ayarlar ortam değişkenlerinden okunur (`app/config.py`). Yerelde `.env` dosyası kullanılabilir;
şablonu `.env.example` içindedir.

| Değişken | Varsayılan | Açıklama |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./vehicle_maintenance.db` | Veritabanı bağlantı adresi. `postgres://` ve `postgresql://` adresleri otomatik olarak `postgresql+psycopg://` sürücüsüne çevrilir. |
| `LOG_LEVEL` | `INFO` | Log seviyesi |
| `APP_ENV` | `development` | Ortam adı; bulutta `production` |
| `PORT` | `8000` | Konteynerin dinlediği port; Render bu değeri kendisi verir |
| `RENDER_GIT_COMMIT` | — | Render'ın her deploy'da verdiği commit; `/health` yanıtında kısaltılmış olarak görünür |
| `TEST_DATABASE_URL` | bellek içi SQLite | Yalnızca testler için; CI'da PostgreSQL servis konteynerini gösterir |

Bağlantı adresleri ve diğer sırlar repoda tutulmaz. Veritabanı adresi Render ortam değişkenlerinde,
deploy hook adresi GitHub Secrets'ta saklanır.

## 8. Dağıtım Görünümü

```mermaid
flowchart LR
    Dev[Geliştirici] -->|dal + pull request| GH[GitHub]
    GH -->|tetikler| CI[GitHub Actions<br/>test + Docker image build]
    CI -->|main'e push ve<br/>testler geçtiyse<br/>deploy hook| RN[Render<br/>Docker container]
    RN -->|DATABASE_URL| NE[(Neon PostgreSQL)]
    K[Kullanıcı] -->|HTTPS| RN
    RN -.->|Health Check<br/>/health| RN
```

### Docker imajı

- **Taban imaj:** `python:3.12.16-slim`, yama sürümüne sabitlenmiş. Yerel, CI ve bulut aynı Python sürümünü kullanır.
- **Çok aşamalı build:** Bağımlılıklar `builder` aşamasında bir sanal ortama kurulur. Son imaja yalnızca bu sanal ortam ve `app/` kodu girer.
- **Root olmayan kullanıcı:** Uygulama `app` kullanıcısıyla (UID 10001) çalışır.
- **`HEALTHCHECK`:** Python standart kütüphanesiyle `/health` çağrılır. İmaja curl gibi ek paket kurulmaz.
- **Port:** Konteyner `PORT` ortam değişkenindeki portu dinler. Aynı imaj yerelde (8000) ve Render'da değişmeden çalışır.
- **`.dockerignore`:** Testler, dokümanlar, `.env`, yerel veritabanı ve sanal ortam imaja girmez.
- **`docker-compose.yml`:** Yerel geliştirme içindir. Uygulama ve SQLite çalışır; SQLite dosyası `app-data` adlı volume'da saklanır.

### CI/CD hattı (`.github/workflows/ci.yml`)

```mermaid
flowchart LR
    T1[Tests SQLite<br/>+ coverage ≥ %80] --> D[Docker image build<br/>+ /health doğrulama]
    T2[Tests PostgreSQL 17<br/>servis konteyneri] --> D
    D -->|yalnızca main'e push| P[Deploy to Render<br/>hook + commit bekleme]
```

| İş | Ne yapar |
|---|---|
| Tests (SQLite) + coverage | Tüm testler; kapsama %80'in altındaysa iş başarısız olur |
| Tests (PostgreSQL) | Aynı testler geçici bir PostgreSQL 17 servis konteynerinde |
| Docker image build | İmaj build edilir, konteyner çalıştırılır. `healthy` olması beklenir, `/health` çağrılır ve root olmayan kullanıcıyla çalıştığı doğrulanır |
| Deploy to Render | Yalnızca `main`'e push'ta, ilk üç iş geçtiyse çalışır. Render deploy hook'unu tetikler, `/health` yanıtındaki `commit` yeni commit'e eşit olana kadar bekler |

- `main` dalı korumalıdır; ilk üç iş geçmeden pull request birleştirilemez.
- Render'da otomatik deploy kapalıdır. Deploy yalnızca CI'dan tetiklenir; böylece buluta yalnızca testleri geçen kod çıkar.
- Deploy işi GitHub `production` ortamını kullanır; deploy geçmişi repo sayfasında "Deployments" altında görünür.
- CI'da yalnızca GitHub'ın resmi eylemleri kullanılır: `actions/checkout`, `actions/setup-python`.

### Bulut

| Bileşen | Seçim |
|---|---|
| Uygulama | Render Free web service, Docker runtime, `*.onrender.com` adresi ve HTTPS |
| Veritabanı | Neon PostgreSQL (Free) |
| Health Check | Render ayarında yol `/health` |
| Adres | https://vehicle-maintenance-tracker-w8ya.onrender.com |

## 9. İzleme ve Loglama

**`/health`:** Veritabanına `SELECT 1` gönderir. Yanıtta durum, veritabanı durumu, sürüm (`app/__init__.py`)
ve çalışan commit bulunur:

```json
{"status": "ok", "database": "ok", "version": "1.0.0", "commit": "cb3bbb7"}
```

Veritabanına ulaşılamazsa `"database": "unreachable"` ile HTTP 503 döner. Docker `HEALTHCHECK` ve
Render Health Check servisi bu durumda sağlıksız sayar. Hata logunda yalnızca hata tipi yazılır; hata
mesajı bağlantı adresi içerebileceği için loglanmaz.

**Loglar:** stdout'a tek satır JSON olarak yazılır (stdlib `logging` ve özel bir formatter; ek paket yok).
- **Başlangıç:** Uygulama başlarken sürüm, ortam ve veritabanı türü (`sqlite` / `postgresql`) loglanır. Adres loglanmaz.
- **İstekler:** Her istek için yöntem, yol, durum kodu ve süre (ms) loglanır.
- **Loglanmayanlar:** Sorgu parametreleri, form verileri ve bağlantı adresleri hiçbir zaman loglanmaz.
- **Gürültü:** `/health` ve `/static/` istekleri yalnızca `LOG_LEVEL=DEBUG` iken görünür; böylece sürekli yoklamalar logu doldurmaz.

```json
{"timestamp": "2026-12-12T15:11:45.225+00:00", "level": "INFO", "logger": "app", "message": "request", "method": "GET", "path": "/vehicles", "status": 200, "duration_ms": 20.9}
```

Loglar Render panelindeki **Logs** sekmesinde okunur ve aranır.

## 10. Test Stratejisi

| Dosya | Hedef |
|---|---|
| `tests/test_vehicle_service.py` | Araç servisi ve araç doğrulama kuralları (plaka biçimi, sınırlar) |
| `tests/test_maintenance_service.py` | Bakım servisi, kilometre güncelleme, geçmiş sıralama/filtreleme, bakım doğrulama kuralları |
| `tests/test_reminder_service.py` | Yaklaşan/geciken sınıflandırması, en son kayıt kuralı, sınır günleri |
| `tests/test_api.py` | Uç noktalar, form hataları, yönlendirmeler, 404 sayfası, şablon çıktısı |
| `tests/test_monitoring.py` | `/health` (sağlıklı ve veritabanı koptuğunda), JSON log biçimi, loglara sır yazılmaması |

`tests/conftest.py`, her test için temiz bir veritabanı kurar. Varsayılan bellek içi SQLite'tır;
`TEST_DATABASE_URL` verilirse aynı testler PostgreSQL üzerinde çalışır.
