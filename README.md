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
- 0.5: Albüm/EP kayıtları, genişletilmiş müzik metadata alanları, ISRC/UPC biçim doğrulaması, katkıda bulunan kişiler, telif beyanları, metadata doğrulama ve değiştirilemez metadata sürüm geçmişi.

## Bilinen sınırlar
Dosyalar bu sürümde yerel depolamada tutulur. Üretim için S3 uyumlu object storage adaptörü, gerçek resumable/multipart yükleme oturumları, virüs tarama ve CDN kurulmalıdır. ISRC/UPC kodları otomatik üretilmez; yalnızca yetkili kayıt/dağıtım kaynağından alınan kodlar girilmelidir. Metadata kontrolü ön doğrulamadır ve partner/platform kabulünü garanti etmez. Gerçek müzik platformu dağıtımı, telif raporu ve ödeme entegrasyonu henüz yoktur. E-posta doğrulama/parola sıfırlama sağlayıcısı bağlı değildir. Ürün üretime hazır olarak değerlendirilmemelidir.
