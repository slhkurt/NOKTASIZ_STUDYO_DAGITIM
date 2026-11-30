# NOKTASIZ STÜDYO / DAĞITIM

Bağımsız sanatçılar için ücretsiz dağıtım modeli ve gelir komisyonu yaklaşımıyla geliştirilen müzik yönetim platformu.

## Teknoloji
- Frontend: React + Vite + JavaScript
- Backend: Python + FastAPI
- Database: PostgreSQL + SQLAlchemy + Alembic
- Media: Mutagen + Pillow + yerel geliştirme depolaması

## Geliştirme
```bash
cp .env.example .env
docker compose up --build
```

Frontend: http://localhost:5173  
Backend API: http://localhost:8000/api/v1  
Swagger: http://localhost:8000/docs

## Temel API
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/artists
- POST /api/v1/songs
- PATCH /api/v1/songs/{song_id}
- POST /api/v1/songs/albums
- POST /api/v1/songs/{song_id}/contributors
- POST /api/v1/songs/{song_id}/rights
- GET /api/v1/songs/{song_id}/metadata/validate
- GET /api/v1/songs/{song_id}/metadata/versions
- POST /api/v1/uploads/audio
- POST /api/v1/uploads/cover
- GET /api/v1/distribution/platforms
- POST /api/v1/distribution/requests
- GET /api/v1/distribution/requests
- GET /api/v1/distribution/requests/{request_id}/events

## Migration ve test
```bash
alembic upgrade head
pytest
```

## Sürüm durumu
- 0.1: React/Vite + FastAPI + PostgreSQL/Docker altyapısı, health uç noktaları ve CI.
- 0.2: Argon2id parola hashleme, JWT access token, HttpOnly refresh cookie rotasyonu, kullanıcı oturumları ve sahiplik kontrollü çoklu sanatçı profilleri.
- 0.3: Şarkı taslak kataloğu, durum filtreleri, şarkı CRUD ve dashboard API.
- 0.4: WAV/FLAC/MP3/M4A yükleme, SHA-256, Mutagen metadata, kare kapak doğrulama/normalize etme, sahiplik kontrollü dosya erişimi ve React yükleme ekranı.
- 0.5: Albüm/EP, genişletilmiş müzik metadata, ISRC/UPC biçim doğrulaması, katkıcılar, telif beyanı, metadata doğrulama ve sürüm geçmişi.
- 0.6: Platform kataloğu, adapter tabanlı dağıtım talep kuyruğu, platform bazlı iç inceleme durumu, idempotency, iptal ve olay geçmişi.

## Gerçek dağıtım sınırı
0.6 sürümündeki sağlayıcı yalnızca NOKTASIZ iç inceleme kuyruğudur. Spotify, Apple Music, YouTube Music, TikTok veya Meta'ya otomatik teslimat yapılmaz; harici release ID, yayın URL'si veya platformda yayında durumu oluşturulmaz. Gerçek dağıtım için yetkili dağıtım ortağı, sözleşme, teknik erişim ve partner adapter'ı ayrıca kurulmalıdır.

## Bilinen sınırlar
Dosyalar yerel depolamada tutulur. Üretim için S3 uyumlu object storage, gerçek resumable/multipart yükleme oturumları, virüs tarama ve CDN kurulmalıdır. ISRC/UPC kodları otomatik üretilmez. Metadata kontrolü partner/platform kabulü değildir. Gerçek platform dağıtımı, telif raporu ve ödeme entegrasyonu henüz yoktur. E-posta doğrulama/parola sıfırlama sağlayıcısı bağlı değildir. Ürün üretime hazır olarak değerlendirilmemelidir.
