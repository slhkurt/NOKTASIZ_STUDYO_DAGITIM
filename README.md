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
0.1 temel altyapı başlangıcıdır. Kimlik doğrulama, müzik dağıtımı, analitik ve gerçek platform ortaklığı henüz uygulanmamıştır. Bu özellikler tamamlanmadan ürün üretime hazır olarak değerlendirilmemelidir.
