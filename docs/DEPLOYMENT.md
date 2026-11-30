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

## DDEX ERN 4.3.2 ve iç ön kontrol worker'ı
- DDEX ERN XSD paketini ve AVS XSD bağımlılığını uygun lisansla temin edin.
- Dosyaları depo kökündeki `ddex-schemas/ern432/` dizinine yerleştirin (şema dosyaları Git'e dahil edilmez).
- `.env` içinde `DDEX_ERN_SCHEMA_VERSION=4.3.2` ve `DDEX_ERN_XSD_PATH=/app/ddex-schemas/ern432/release-notification.xsd` ayarlayın.
- `docker compose up --build` API ile ayrı `distribution-worker` servisini başlatır.
- Worker yalnızca metadata/varlık uygunluğunu ve yerel XSD yapısal doğrulamasını yapar. DDEX yayın profili, lisans, hak incelemesi veya DSP teslimatı yapmaz.
- Worker logları: `docker compose logs -f distribution-worker`.
- Ayrıntılı açıklama: [Phase 1.8 DDEX doğrulama ve worker](PHASE_1_8_DDEX_VALIDATION_AND_WORKER.md).

Bu depo henüz canlı DSP dağıtım servisi değildir. DDEX 4.3.2 XSD geçişi ve profil kuralları, yetkili şema paketi kurulduktan sonra gerçek yayın örnekleriyle doğrulanmalıdır.
