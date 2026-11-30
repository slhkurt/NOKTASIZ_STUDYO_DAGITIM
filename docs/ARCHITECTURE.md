# Mimari — NOKTASIZ STÜDYO

## Modular monolith
React/Vite istemcisi FastAPI uygulamasına /api/v1 üzerinden erişir. Backend; API router, service, repository ve adapter katmanlarıyla genişletilir.

## Temel kararlar
- PostgreSQL üretim veritabanıdır; SQLite yalnızca yerel hızlı geliştirme/test içindir.
- SQLAlchemy 2.x ORM ve Alembic migration kullanılır.
- Kullanıcı verileri sanatçı sahipliği üzerinden izole edilir.
- Dağıtım sağlayıcıları adapter arayüzü ile izole edilir.
- Gerçek entegrasyon yoksa demo verisi açıkça etiketlenir.

## Medya akışı — 0.4
- İstemci multipart form-data ile şarkı kimliği ve dosyayı gönderir.
- API şarkının giriş yapan kullanıcıya ait olduğunu doğrular.
- Ses dosyasında uzantı, içerik imzası, boyut ve Mutagen metadata kontrolleri yapılır.
- Kapak dosyası Pillow ile açılır, kare ve minimum çözünürlük kontrollerinden geçer, RGB JPEG'e normalize edilir.
- Dosya anahtarları rastgele üretilir; istemci dosya yolu belirleyemez.
- SHA-256 özeti ve metadata song_assets tablosunda saklanır.
- Dosya listeleme/indirme istekleri tekrar sahiplik kontrolünden geçer.
- Yerel depolama geliştirme adaptörüdür; üretimde S3 uyumlu adaptör gereklidir.
