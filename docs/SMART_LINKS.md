# Smart Link ve QR — 1.0

## Oluşturma
Kullanıcı kendi sanatçı kataloğundaki bir şarkıyı seçer ve Spotify, Apple Music, YouTube Music, TikTok veya Meta platformlarından en az bir resmi HTTPS bağlantısı ekler. Alan adı platforma göre doğrulanır.

## Paylaşım
- Tek public slug
- Public landing page
- Platform yönlendirme endpoint'i
- PNG QR kodu
- Tıklama sayacı
- Referrer ve user-agent bilgisi (IP adresi saklanmaz)

## API
- POST /api/v1/smart-links
- GET /api/v1/smart-links
- GET /api/v1/smart-links/{id}
- GET /api/v1/smart-links/{id}/qr
- GET /api/v1/smart-links/public/{slug}
- GET /api/v1/smart-links/public/{slug}/qr
- GET /api/v1/smart-links/public/{slug}/go/{platform_code}

QR bağlantısı `PUBLIC_APP_URL` üzerinden `/s/{slug}` sayfasını açar. Üretimde PUBLIC_APP_URL gerçek HTTPS domain olarak yapılandırılmalıdır.

## Pre-Save
Pre-Save bu sürümde uygulanmamıştır. İlgili platformun desteklediği resmi OAuth/API akışı ve izinleri olmadan Pre-Save işlevi gösterilmez.
