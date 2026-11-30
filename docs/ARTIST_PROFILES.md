# Sanatçı platform profilleri — 0.8

## Desteklenen platformlar
- Spotify
- Apple Music
- YouTube Music
- TikTok
- Instagram / Facebook Music

Her sanatçı için platform başına bir profil bağlantısı saklanır. URL alan adı platform koduna göre doğrulanır. Profil ID'si isteğe bağlıdır.

## API
- GET /api/v1/profiles?artist_id={id}
- POST /api/v1/profiles
- PATCH /api/v1/profiles/{profile_id}
- POST /api/v1/profiles/{profile_id}/verification
- GET /api/v1/profiles/{profile_id}/verifications

Profil oluşturma ve düzenleme işlemleri sanatçı sahipliği kontrolüyle korunur. Kullanıcı doğrulanmış durumunu kendisi atayamaz.

## Doğrulama sınırı
Doğrulama talebi uygulama içinde manuel takip kaydı oluşturur. Platforma otomatik başvuru gönderilmez ve doğrulanmış statüsü üretilmez. Kullanıcı ilgili platformun resmi sanatçı portalındaki süreci tamamlamalıdır. Gerçek platform API'si/partner yetkisi bulunmadan profil claim işlemi otomatikleştirilmez.
