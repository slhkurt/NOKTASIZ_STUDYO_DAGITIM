# Hesap güvenliği — 1.2

## E-posta doğrulama
Kayıt sırasında kriptografik rastgele token üretilir; veritabanında yalnızca SHA-256 özeti tutulur. Token tek kullanımlıdır ve varsayılan 24 saatte sona erer. Production ortamında doğrulanmamış hesapların girişine izin verilmez. Yeniden gönderim uç noktası hesap varlığını açığa çıkarmaz ve gönderim aralığıyla sınırlandırılır.

## Şifre sıfırlama
Şifre sıfırlama isteği hesap varlığını açığa çıkarmayan genel yanıt döndürür. Token tek kullanımlıdır; varsayılan 30 dakikada sona erer. Şifre değişince tüm aktif refresh oturumları iptal edilir. Parola Argon2id ile yeniden hashlenir.

## SMTP
Gerekli ortam değişkenleri:
- `SMTP_HOST`
- `SMTP_PORT` (varsayılan 587)
- `SMTP_USERNAME`
- `SMTP_PASSWORD`
- `SMTP_FROM_EMAIL`
- `SMTP_STARTTLS`
- `PUBLIC_APP_URL`

Production ortamında kayıt için SMTP host ve gönderici adresi zorunludur. Geliştirme ortamında SMTP yapılandırılmamışsa e-posta gönderimi atlanır; doğrulama testlerinde gönderim adaptörü mock'lanır. Üretime çıkmadan önce gerçek SMTP sağlayıcısı, DNS SPF/DKIM/DMARC ve teslim edilebilirlik ayarları yapılandırılmalıdır.

## API
- `POST /api/v1/auth/verify-email`
- `POST /api/v1/auth/resend-verification`
- `POST /api/v1/auth/password-reset/request`
- `POST /api/v1/auth/password-reset/confirm`

## Güvenlik notları
- Ham token veritabanında saklanmaz.
- Kullanılmış token tekrar kullanılamaz.
- E-posta adresi varlığı reset/resend yanıtlarından anlaşılamaz.
- Şifre sıfırlama tüm mevcut oturumları iptal eder.
- Token e-postaları düz metindir; üretimde HTML şablon, e-posta sağlayıcısı webhook'ları ve abuse/rate-limit izleme ayrıca değerlendirilebilir.
