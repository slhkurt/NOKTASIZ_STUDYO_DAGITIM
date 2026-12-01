# NOKTASIZ STÜDYO — Cloudflare API ve ilk hesap kurulumu

Bu çalışma, mevcut FastAPI uygulamasının tamamının Cloudflare'a taşındığı anlamına gelmez. Bu ilk Worker yalnızca sağlık, sistem durumu, tek sahip kaydı, e-posta doğrulama, giriş, yenileme ve çıkış uçlarını sağlar. Katalog, müzik yükleme, dağıtım, analiz ve diğer FastAPI modülleri ayrıca taşınmalıdır.

## Kaynaklar (ücretsiz katmanla başla)

1. Cloudflare Dashboard → Workers & Pages → D1 SQL Database → Create database.
2. Veritabanı adı: `noktasiz-studyo-db`.
3. D1 veritabanının Database ID değerini kopyala.
4. `cloudflare/worker/wrangler.toml` içindeki `REPLACE_WITH_D1_DATABASE_ID` değerini değiştir.
5. Worker klasöründe Wrangler CLI ile:
   ```bash
   npx wrangler d1 migrations apply noktasiz-studyo-db --remote
   npx wrangler secret put SINGLE_USER_EMAIL
   npx wrangler secret put JWT_SECRET
   npx wrangler secret put RESEND_API_KEY
   npx wrangler secret put FROM_EMAIL
   npx wrangler deploy
   ```
   `SINGLE_USER_EMAIL` yalnızca sahibin kayıt olmasına izin verir. `JWT_SECRET` için en az 32 rastgele karakter kullan. `RESEND_API_KEY` ve doğrulanmış gönderici adresi Resend hesabından alınır. Hiçbir gizli değeri GitHub'a veya sohbete koyma.
6. Worker'ın varsayılan `workers.dev` URL'sini kopyala.
7. Cloudflare Pages → noktasiz-studyo-dagitim → Settings → Variables and Secrets → Production bölümüne `API_ORIGIN` değişkenini ekle. Değer: `https://WORKER-ADRESIN.workers.dev`.
8. Pages projesinde yeni deployment başlat. Frontend üretim API adresi otomatik olarak aynı kaynaklı `/api/v1` yolunu kullanır.

## İlk hesap

- Uygulama adresini aç, ücretsiz hesap oluştur.
- `SINGLE_USER_EMAIL` ile birebir aynı e-posta adresini kullan.
- Gelen doğrulama e-postasındaki bağlantıyı aç.
- Uygulamaya dönüp giriş yap.

## Güvenlik ve sınırlar

- Bu kurulum tek sahip hesabı içindir; halka açık kayıt yoktur.
- Şifreler PBKDF2-SHA256 ile hashlenir; refresh token veritabanında yalnızca SHA-256 özetiyle tutulur.
- Resend e-posta gönderimi için hesap/API anahtarı ve doğrulanmış gönderici alan adı gerekir. Resend'in ücretsiz kotası ve doğrulama gereklilikleri değişebilir.
- D1, Worker ve Pages ücretsiz plan sınırlarına tabidir; aşımda ücretli plana geçiş yapma.
- Bu Worker şu anda yalnızca kimlik doğrulama ve sistem endpoint'lerini sunar. Diğer API uçları 404 döndürür; üretim müzik kataloğu ve dosya yükleme için ek taşıma gerekir.
- Mevcut PostgreSQL/FastAPI verisi otomatik taşınmaz. Mevcut veriyi silme veya eski backend'i kapatma.
