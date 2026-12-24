# Araç Bakım Takip Sistemi

[![CI](https://github.com/emirhangnr/vehicle-maintenance-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/emirhangnr/vehicle-maintenance-tracker/actions/workflows/ci.yml)

Araçların bakım ve servis kayıtlarını yöneten, yaklaşan ve geciken bakımları hatırlatan web uygulaması.

> YZM6443 Modern Yazılım Mühendisliği: Bulut ve DevOps — dönem projesi.
> Projenin asıl amacı Git, otomatik test, CI/CD, Docker ve bulut süreçlerini uçtan uca uygulamaktır.

**Durum:** Geliştirme aşamasında (Hafta 2 — gereksinimler, mimari, veri modeli)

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
- **FR-1.7** Plaka Türkiye plaka biçiminde olmalıdır (il kodu 01–81, 1–3 harf, harf sayısına göre 2–5 rakam) ve
  `34 ABC 123` biçiminde saklanır. Marka ve model en fazla 30 karakterdir; yalnızca harf, rakam, boşluk ve `- . /` içerebilir.
- **FR-1.3** Model yılı 1950 ile gelecek yıl arasında, kilometre 0 ile 2.000.000 arasında olmalıdır. Araç
  düzenlenirken kilometre, kayıtlı bakımlardaki en yüksek kilometrenin altına düşürülemez.
- **FR-1.4** Kayıtlı araçlar liste halinde görüntülenebilmelidir.
- **FR-1.5** Bir aracın bilgileri güncellenebilmelidir.
- **FR-1.6** Bir araç silindiğinde ona ait tüm bakım kayıtları da silinmelidir.

### F2 — Bakım kaydı ekleme

- **FR-2.1** Kullanıcı bir araca bakım tipi, bakım tarihi, bakım anındaki kilometre, maliyet ve not girerek
  bakım kaydı ekleyebilmelidir.
- **FR-2.2** Bakım tipi ve bakım tarihi zorunludur; bakım tarihi bugünden sonra olamaz; kilometre ve maliyet negatif olamaz.
- **FR-2.6** Bakım tipi listeden seçilir; listede olmayan bakımlar için "Diğer" seçilip bakım tipi yazılır.
- **FR-2.3** Kayda isteğe bağlı olarak bir sonraki bakım tarihi ve/veya kilometresi girilebilmelidir.
- **FR-2.4** Bir sonraki bakım tarihi, bakım tarihinden önce olamaz; bir sonraki bakım kilometresi aracın güncel
  kilometresinden ve bakım anındaki kilometreden büyük olmalıdır.
- **FR-2.5** Bakım kaydındaki kilometre aracın güncel kilometresinden büyükse, aracın güncel kilometresi
  bu değere güncellenir.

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

## Teknolojiler

- Python 3.12, FastAPI, Jinja2, SQLAlchemy
- SQLite (yerel ve CI), Neon Postgres (bulut)
- pytest, pytest-cov
- GitHub Actions (CI/CD), Docker, Render

## Kurulum

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
cp .env.example .env
```

## Çalıştırma

```bash
uvicorn app.main:app --reload
```

## Test

```bash
pytest
pytest --cov=app --cov-report=term-missing
```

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
{"status": "ok", "database": "ok", "version": "1.0.0", "commit": "069102d"}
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

## Bağlantılar

| | |
|---|---|
| Kanban Board | https://github.com/users/emirhangnr/projects/1 |
| CI/CD Pipeline | https://github.com/emirhangnr/vehicle-maintenance-tracker/actions |
| Bulut Uygulaması | https://vehicle-maintenance-tracker-w8ya.onrender.com |

## Gizlilik

Uygulama kişisel veri toplamaz. Örnek verilerin tamamı uydurmadır; gerçek plaka veya isim içermez.
Bağlantı bilgileri ve diğer sırlar yalnızca ortam değişkenlerinden okunur, repoda tutulmaz.
