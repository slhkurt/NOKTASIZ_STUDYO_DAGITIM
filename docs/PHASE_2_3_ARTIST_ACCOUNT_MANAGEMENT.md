# Phase 2.3 — Sanatçı hesabı ve profil yönetimi

## Kapsam
- Sanatçı panelinde sanatçı adı, biyografi, müzik türü, ülke ve dil alanlarını güncelleme.
- Sanatçı profilini silme.
- Bağlı Spotify, Apple Music, YouTube Music, TikTok ve Meta profil URL'lerini düzenleme veya silme.
- Profil sahipliği, URL alan adı doğrulaması ve API testleri.

## API
- PATCH /api/v1/artists/{artist_id} (mevcut, panelden bağlandı)
- DELETE /api/v1/artists/{artist_id} (mevcut, panelden bağlandı)
- PATCH /api/v1/profiles/{profile_id} (mevcut, panelden bağlandı)
- DELETE /api/v1/profiles/{profile_id} (bu aşamada eklendi)

Tüm işlemler oturum açmış kullanıcının sahip olduğu sanatçı profilleriyle sınırlandırılır. Başka bir kullanıcının profilini düzenleme veya silme girişimi 404 döndürür.

## Sınırlar
- Profil resmi için güvenli dosya depolama ve görsel moderasyon/validasyon hattı henüz eklenmedi.
- Platform bağlantısı düzenlemek veya doğrulama talebini takip etmek, Spotify for Artists/Apple Music for Artists üzerinde otomatik sahiplenme veya doğrulama değildir.
- E-posta değiştirme, hesap silme/veri dışa aktarma, KYC, IBAN, vergi ve gerçek sanatçı ödemeleri bu aşamanın kapsamında değildir.
