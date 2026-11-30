# NOKTASIZ STÜDYO / DAĞITIM

Bağımsız sanatçılar için ücretsiz dağıtım modeli ve gelir komisyonu yaklaşımıyla geliştirilen müzik yönetim platformu.

## Teknoloji
- Frontend: React + Vite + JavaScript
- Backend: Python + FastAPI
- Database: PostgreSQL + SQLAlchemy + Alembic
- Mimari: Modular Monolith + Adapter Architecture

## Geliştirme
```bash
cp .env.example .env
docker compose up --build
```

Frontend: http://localhost:5173  
Backend API: http://localhost:8000/api/v1  
Swagger: http://localhost:8000/docs

## API kontrolleri
- GET /api/v1/health
- GET /api/v1/system/status
- GET /api/v1/system/version

## Migration ve test
Backend konteynerinde:
```bash
alembic upgrade head
pytest
```

## Sürüm durumu
- 0.1: React/Vite + FastAPI + PostgreSQL/Docker altyapısı, health uç noktaları ve CI.
- 0.2: Argon2id parola hashleme, JWT access token, HttpOnly refresh cookie rotasyonu, kullanıcı oturumları ve sahiplik kontrollü çoklu sanatçı profilleri.
- 0.3: Şarkı taslak kataloğu, durum filtreleri, şarkı CRUD ve gerçek veritabanı sayımlarıyla dashboard API.

E-posta doğrulama/parola sıfırlama sağlayıcısı, müzik kataloğu, dosya yükleme, dağıtım ortaklığı, analitik ve finans modülleri henüz tamamlanmamıştır. Ürün üretime hazır olarak değerlendirilmemelidir.
