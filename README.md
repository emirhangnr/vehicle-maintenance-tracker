# Araç Bakım Takip Sistemi

[![CI](https://github.com/emirhangnr/vehicle-maintenance-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/emirhangnr/vehicle-maintenance-tracker/actions/workflows/ci.yml)

Araçların bakım ve servis kayıtlarını yöneten, yaklaşan ve geciken bakımları hatırlatan web uygulaması.

> YZM6443 Modern Yazılım Mühendisliği: Bulut ve DevOps — dönem projesi.
> Projenin asıl amacı Git, otomatik test, CI/CD, Docker ve bulut süreçlerini uçtan uca uygulamaktır.

**Durum:** Sürüm 1.0.0 — 4 temel fonksiyon ve DevOps hattı (test, CI, Docker, CD, izleme) tamamlandı.

**Canlı uygulama:** https://vehicle-maintenance-tracker-w8ya.onrender.com
(Render ücretsiz planında servis 15 dakika işlem görmezse uyur; ilk istek ~1 dakika sürebilir.)

| | |
|---|---|
| Git Repository | https://github.com/emirhangnr/vehicle-maintenance-tracker |
| Kanban Board | https://github.com/users/emirhangnr/projects/1 |
| CI/CD Pipeline | https://github.com/emirhangnr/vehicle-maintenance-tracker/actions |
| Bulut Uygulaması | https://vehicle-maintenance-tracker-w8ya.onrender.com |
| Sağlık kontrolü | https://vehicle-maintenance-tracker-w8ya.onrender.com/health |
| API dokümantasyonu | https://vehicle-maintenance-tracker-w8ya.onrender.com/docs |
| Mimari doküman | [docs/architecture.md](docs/architecture.md) |

## Temel Fonksiyonlar

| # | Fonksiyon | Açıklama |
|---|---|---|
| F1 | Araç yönetimi (CRUD) | Araç ekleme, listeleme, güncelleme, silme |
| F2 | Bakım kaydı ekleme | Bakım tipi, tarih, kilometre, maliyet, notlar, sonraki bakım tarihi/km |
| F3 | Bakım geçmişi | Araç bazlı geçmiş, tarihe göre sıralama, bakım tipine göre filtreleme |
| F4 | Bakım hatırlatma | 30 gün içinde dolacak bakımlar "yaklaşan", tarihi/km'si geçenler "geciken" |

## Fonksiyonel Gereksinimler

### F1 — Araç yönetimi

- **FR-1.1** Kullanıcı plaka, marka, model, model yılı ve güncel kilometre girerek araç ekleyebilmelidir.
- **FR-1.2** Plaka, marka ve model zorunludur; plaka sistemde benzersiz olmalıdır.
- **FR-1.3** Model yılı 1950 ile gelecek yıl arasında, kilometre 0 ile 2.000.000 arasında olmalıdır. Araç
  düzenlenirken kilometre, kayıtlı bakımlardaki en yüksek kilometrenin altına düşürülemez.
- **FR-1.4** Kayıtlı araçlar liste halinde görüntülenebilmelidir.
- **FR-1.5** Bir aracın bilgileri güncellenebilmelidir.
- **FR-1.6** Bir araç silindiğinde ona ait tüm bakım kayıtları da silinmelidir.
- **FR-1.7** Plaka Türkiye plaka biçiminde olmalıdır (il kodu 01–81, 1–3 harf, harf sayısına göre 2–5 rakam) ve
  `34 ABC 123` biçiminde saklanır. Marka ve model en fazla 30 karakterdir; yalnızca harf, rakam, boşluk ve `- . /` içerebilir.

### F2 — Bakım kaydı ekleme

- **FR-2.1** Kullanıcı bir araca bakım tipi, bakım tarihi, bakım anındaki kilometre, maliyet ve not girerek
  bakım kaydı ekleyebilmelidir.
- **FR-2.2** Bakım tipi ve bakım tarihi zorunludur; bakım tarihi bugünden sonra olamaz; kilometre ve maliyet negatif olamaz.
- **FR-2.3** Kayda isteğe bağlı olarak bir sonraki bakım tarihi ve/veya kilometresi girilebilmelidir.
- **FR-2.4** Bir sonraki bakım tarihi, bakım tarihinden önce olamaz; bir sonraki bakım kilometresi aracın güncel
  kilometresinden ve bakım anındaki kilometreden büyük olmalıdır.
- **FR-2.5** Bakım kaydındaki kilometre aracın güncel kilometresinden büyükse, aracın güncel kilometresi
  bu değere güncellenir.
- **FR-2.6** Bakım tipi listeden seçilir; listede olmayan bakımlar için "Diğer" seçilip bakım tipi yazılır.

### F3 — Bakım geçmişi

- **FR-3.1** Araç detay sayfasında o araca ait tüm bakım kayıtları listelenmelidir.
- **FR-3.2** Liste bakım tarihine göre (varsayılan: en yeni önce) sıralanabilmelidir.
- **FR-3.3** Liste bakım tipine göre filtrelenebilmelidir.
- **FR-3.4** Hatalı girilen bir bakım kaydı silinebilmelidir; aracın kilometresi geri alınmaz, hatırlatmalar
  kalan kayıtlara göre yeniden hesaplanır.

### F4 — Bakım hatırlatma

- **FR-4.1** Bir sonraki bakım tarihi bugünden itibaren 30 gün içinde olan kayıtlar **yaklaşan** olarak listelenmelidir.
- **FR-4.2** Bir sonraki bakım tarihi geçmiş **veya** aracın güncel kilometresi bir sonraki bakım kilometresine
  ulaşmış kayıtlar **geciken** olarak listelenmelidir.
- **FR-4.3** Geciken bir kayıt aynı anda yaklaşan listesinde gösterilmez.
- **FR-4.4** Yalnızca her aracın her bakım tipindeki **en son** kaydı hatırlatmaya dahil edilir; yeni bir bakım
  girildiğinde eski hatırlatma kendiliğinden düşer.
- **FR-4.5** Ana sayfa (dashboard) yaklaşan ve geciken bakımları ayrı bölümlerde göstermelidir.

### Fonksiyonel olmayan gereksinimler

- **NFR-1** Uygulama `GET /health` ile durumunu JSON olarak bildirmelidir.
- **NFR-2** Veritabanı bağlantısı ve diğer ayarlar yalnızca ortam değişkenlerinden okunmalıdır.
- **NFR-3** Aynı kod yerelde SQLite, bulutta PostgreSQL ile çalışmalıdır.
- **NFR-4** Arayüz ve hata mesajları Türkçe olmalıdır.

### Kapsam dışı

Kullanıcı yönetimi ve giriş, bildirim/e-posta gönderimi, ödeme, PWA/mobil uygulama ve çoklu dil desteği
bu projenin kapsamında değildir.

## Ekran Görüntüleri

| Panel — yaklaşan ve geciken bakımlar | Araç listesi |
|---|---|
| ![Panel](docs/screenshots/panel.png) | ![Araçlar](docs/screenshots/araclar.png) |
| **Araç detayı ve bakım geçmişi** | **Hatırlatmalar** |
| ![Araç detayı](docs/screenshots/arac-detay.png) | ![Hatırlatmalar](docs/screenshots/hatirlatmalar.png) |
| **Bakım kaydı — "Diğer" bakım tipi** | **Form doğrulama — hatalı plaka** |
| ![Bakım modalı](docs/screenshots/bakim-modal-diger.png) | ![Araç formu hata](docs/screenshots/arac-modal-hata.png) |
| **Bulunamayan sayfa** | |
| ![404 sayfası](docs/screenshots/404-sayfasi.png) | |

## Teknolojiler

| Alan | Kullanılan |
|---|---|
| Uygulama | Python 3.12, FastAPI, Jinja2, SQLAlchemy, Pydantic |
| Veritabanı | SQLite (yerel ve CI), PostgreSQL — Neon (bulut) |
| Test | pytest, pytest-cov, httpx (FastAPI TestClient) |
| CI/CD | GitHub Actions |
| Konteyner | Docker, Docker Compose |
| Bulut | Render (Docker web service) |
| Proje takibi | GitHub Projects (Kanban), GitHub Issues ve Milestones |

Arayüz yalnızca projenin kendi CSS dosyasını ve küçük bir JavaScript dosyasını kullanır; harici font,
CDN veya CSS/JS kütüphanesi yoktur.

## Proje Yapısı

```
app/
├── main.py            # FastAPI uygulaması, istek loglama, 404 sayfası
├── config.py          # Ortam değişkenlerinden ayarlar
├── database.py        # SQLAlchemy engine ve oturum
├── logging_config.py  # Tek satır JSON log formatı
├── seed.py            # Uydurma örnek veriler
├── models/            # SQLAlchemy modelleri (Vehicle, MaintenanceRecord)
├── schemas/           # Form doğrulama (Pydantic)
├── services/          # İş mantığı: araç, bakım, hatırlatma, sağlık kontrolü
├── routers/           # HTTP rotaları
├── templates/         # Jinja2 şablonları
└── static/            # CSS ve JavaScript
tests/                 # pytest testleri (servis + API + izleme)
docs/                  # Mimari doküman, ekran görüntüleri, kanıtlar, Kanban snapshot'ları
.github/workflows/     # CI/CD hattı (ci.yml)
Dockerfile, docker-compose.yml
```

Katmanlar, veri modeli ve uç noktalar için bkz. [docs/architecture.md](docs/architecture.md).

## Kurulum

Gereksinim: Python 3.12.

```bash
git clone https://github.com/emirhangnr/vehicle-maintenance-tracker.git
cd vehicle-maintenance-tracker
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

| Ortam değişkeni | Varsayılan | Açıklama |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./vehicle_maintenance.db` | Veritabanı bağlantı adresi (PostgreSQL adresleri de kabul edilir) |
| `LOG_LEVEL` | `INFO` | Log seviyesi |
| `APP_ENV` | `development` | Ortam adı; loglarda görünür |

## Çalıştırma

```bash
uvicorn app.main:app --reload
python -m app.seed                 # isteğe bağlı: uydurma örnek veriler
```

Uygulama http://localhost:8000 adresinde, OpenAPI dokümantasyonu http://localhost:8000/docs adresinde açılır.
Tablolar ilk çalıştırmada otomatik oluşturulur.

## Test

```bash
pytest
pytest --cov=app --cov-report=term-missing
```

77 test; servis katmanı (araç, bakım, hatırlatma), HTTP uç noktaları ve izleme (`/health`, JSON loglar)
test edilir. Kapsama %95'in üzerindedir; CI'da %80'in altı başarısız sayılır.

Testler varsayılan olarak bellek içi SQLite kullanır. `TEST_DATABASE_URL` verilirse aynı testler o
veritabanında (ör. PostgreSQL) çalışır.

## Docker

İmaj `python:3.12.16-slim` tabanlıdır; çok aşamalı build ile yalnızca bağımlılıklar ve uygulama kodu
son imaja girer, uygulama root olmayan bir kullanıcıyla çalışır. Konteyner `PORT` ortam değişkenindeki
portu dinler (varsayılan `8000`) ve `HEALTHCHECK` ile `/health` endpoint'ini düzenli olarak kontrol eder.

```bash
docker build -t vehicle-maintenance-tracker .
docker run -d --name vmt -p 8000:8000 vehicle-maintenance-tracker
docker ps                          # STATUS sütununda (healthy) görünmeli
```

Yerel geliştirme için `docker-compose.yml` kullanılabilir; SQLite veritabanı `app-data` adlı Docker
volume'unda saklanır ve konteyner yeniden başlatılsa da veriler korunur:

```bash
docker compose up -d --build
docker compose exec app python -m app.seed   # isteğe bağlı: örnek veriler
docker compose down                          # verileri silmek için: docker compose down -v
```

Uygulama http://localhost:8000 adresinde açılır.

## İzleme ve Loglama

`GET /health` uygulamanın ve veritabanı bağlantısının durumunu döner. Veritabanına ulaşılamazsa
HTTP 503 döner; Docker `HEALTHCHECK` ve Render Health Check bu endpoint'i kullanır.

```json
{"status": "ok", "database": "ok", "version": "1.0.0", "commit": "cb3bbb7"}
```

`commit` alanı Render'daki deploy'un commit kısaltmasıdır; yerelde `null` olur.

Loglar stdout'a tek satır JSON olarak yazılır. Her istek için yöntem, yol, durum kodu ve süre
kaydedilir; sorgu parametreleri, form verileri ve veritabanı bağlantı adresi loglanmaz.
`/health` ve statik dosya istekleri yalnızca `LOG_LEVEL=DEBUG` iken görünür.

```json
{"timestamp": "2026-12-12T15:11:45.225+00:00", "level": "INFO", "logger": "app", "message": "request", "method": "GET", "path": "/vehicles", "status": 200, "duration_ms": 20.9}
```

## CI/CD

Her pull request'te ve `main`'e her push'ta GitHub Actions şu işleri çalıştırır:

1. **Tests (SQLite) + coverage** — testler ve en az %80 kapsama şartı
2. **Tests (PostgreSQL)** — aynı testler geçici bir PostgreSQL 17 konteynerinde
3. **Docker image build** — imaj build edilir, konteyner çalıştırılıp `/health` doğrulanır
4. **Deploy to Render** — yalnızca `main`'e push'ta ve ilk üç iş geçtiyse: Render deploy hook'u
   tetiklenir, ardından `/health` yanıtındaki `commit` yeni commit'e eşit olana kadar beklenir

`main` dalı korumalıdır: ilk üç iş geçmeden pull request merge edilemez. Render'da otomatik deploy
kapalıdır; buluta yalnızca testleri geçen kod çıkar. Deploy hook adresi yalnızca GitHub Secrets'ta
(`RENDER_DEPLOY_HOOK_URL`), veritabanı adresi yalnızca Render ortam değişkenlerinde tutulur.

## Git Akışı ve Proje Takibi

- **GitHub Flow:** `main` her zaman çalışır durumdadır; her görev `feature/*`, `fix/*`, `ci/*`, `docs/*`
  gibi ayrı bir dalda geliştirilir, pull request ile ve CI geçtikten sonra birleştirilir, dal silinir.
- **Commit mesajları** Conventional Commits biçimindedir (`feat:`, `fix:`, `test:`, `ci:`, `docs:`, `chore:`).
- **Kanban:** Her görev bir GitHub issue'sudur; haftalık milestone'a bağlanır ve Todo → In Progress → Done
  sütunlarında ilerler. Pull request açıklamasındaki `Closes #N` ile issue birleştirmede kapanır.
  Haftalık pano görüntüleri [docs/kanban/](docs/kanban/) klasöründedir.

## DevOps Kanıtları

| Kanıt | Görüntü |
|---|---|
| CI kontrolleri pull request'te geçti | [branch-protection.png](docs/evidence/branch-protection.png) |
| Bilerek bozulan test merge'ü engelledi | [failed-test.png](docs/evidence/failed-test.png) |
| CI'da test + Docker image build | [docker-image-build.png](docs/evidence/docker-image-build.png) |
| Yerel `docker build` | [docker-build.png](docs/evidence/docker-build.png) |
| Yerel `docker run` / `docker ps` | [docker-run.png](docs/evidence/docker-run.png), [docker-ps.png](docs/evidence/docker-ps.png) |
| Render deploy logu | [render-deploy-log.png](docs/evidence/render-deploy-log.png) |
| Render'da PostgreSQL ile JSON log | [render-db-log.png](docs/evidence/render-db-log.png) |
| Render Health Check ayarı | [render-health.png](docs/evidence/render-health.png) |

## Gizlilik

Uygulama kişisel veri toplamaz. Örnek verilerin tamamı uydurmadır; gerçek plaka veya isim içermez.
Bağlantı bilgileri ve diğer sırlar yalnızca ortam değişkenlerinden okunur, repoda tutulmaz.
