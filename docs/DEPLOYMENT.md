# Geliştirme kurulumu

1. .env.example dosyasını .env olarak kopyalayın.
2. Geliştirme parolasını ve SECRET_KEY değerini değiştirin.
3. `docker compose up --build`
4. Frontend: http://localhost:5173
5. Backend: http://localhost:8000
6. OpenAPI: http://localhost:8000/docs

## Medya depolaması
Yerel geliştirmede `MEDIA_STORAGE_PATH` varsayılan olarak ./media konumudur. Bu dizin sürüm kontrolüne alınmaz. Üretimde kalıcı S3 uyumlu object storage, özel bucket, lifecycle politikası, yedekleme, antivirüs taraması ve imzalı erişim URL'leri yapılandırılmalıdır.

## Üretim öncesi zorunlu işler
- HTTPS ve güvenli secret yönetimi
- Üretim PostgreSQL ve otomatik yedekleme/geri yükleme testi
- S3 uyumlu object storage
- Resumable/multipart upload
- Dosya tarama ve kötü amaçlı içerik kontrolleri
- Monitoring, error tracking ve alarm
- KVKK, telif ve sözleşme incelemesi
- Gerçek dağıtım ortağı ve yetkili teslim entegrasyonu

Bu depo şu an üretime hazır bir dağıtım servisi değildir.
