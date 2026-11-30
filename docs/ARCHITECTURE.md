# Mimari — NOKTASIZ STÜDYO

## Sürüm 0.1
Modüler monolith yaklaşımı kullanılır. React/Vite istemcisi FastAPI uygulamasına /api/v1 üzerinden erişir. Backend API, service, repository ve adapter katmanlarına ayrılarak genişletilecektir.

## Temel kararlar
- PostgreSQL üretim veritabanıdır; SQLite yalnızca yerel hızlı geliştirme/test içindir.
- SQLAlchemy 2.x ORM ve Alembic migration kullanılır.
- Dosyalar storage adapter üzerinden saklanır.
- Dağıtım sağlayıcıları adapter arayüzü ile izole edilir.
- Gerçek entegrasyon yoksa demo verisi açıkça etiketlenir.
