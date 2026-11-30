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

## API
- GET /api/v1/health
- GET /api/v1/system/status
- GET /api/v1/system/version
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/artists
- POST /api/v1/songs
- POST /api/v1/uploads/audio
- POST /api/v1/uploads/cover
- GET /api/v1/uploads/songs/{song_id}/assets
- GET /api/v1/uploads/assets/{asset_id}/file

Ses yükleme multipart form alanları: `song_id` ve `file`. Desteklenen uzantılar WAV, FLAC, MP3 ve M4A; varsayılan üst sınır 500 MB. Kapak yükleme aynı form alanlarını kullanır; JPG/PNG, kare ve en az 1400×1400 piksel olmalıdır. Kapak görseli RGB JPEG olarak normalize edilir. Dosya indirme işlemleri oturum ve sanatçı sahipliği kontrolünden geçer.

## Migration ve test
Backend konteynerinde:
```bash
alembic upgrade head
pytest
```

## Sürüm durumu
- 0.1: React/Vite + FastAPI + PostgreSQL/Docker altyapısı, health uç noktaları ve CI.
- 0.2: Argon2id parola hashleme, JWT access token, HttpOnly refresh cookie rotasyonu, kullanıcı oturumları ve sahiplik kontrollü çoklu sanatçı profilleri.
- 0.3: Şarkı taslak kataloğu, durum filtreleri, şarkı CRUD ve dashboard API.
- 0.4: WAV/FLAC/MP3/M4A yükleme, SHA-256 bütünlük özeti, Mutagen ses metadata okuma, kare kapak doğrulama/normalize etme, kullanıcıya özel dosya erişimi ve React yükleme ekranı.

## Bilinen sınırlar
Dosyalar bu sürümde yerel depolamada tutulur. Üretim için S3 uyumlu object storage adaptörü, resumable/multipart oturum yönetimi, virüs tarama ve CDN henüz kurulmalıdır. Bu sürümde gerçek müzik platformlarına dağıtım, telif raporu veya ödeme entegrasyonu yoktur. E-posta doğrulama/parola sıfırlama sağlayıcısı da henüz bağlı değildir. Ürün üretime hazır olarak değerlendirilmemelidir.
