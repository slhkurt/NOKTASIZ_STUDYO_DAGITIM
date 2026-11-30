# SEO ve tanıtım stüdyosu — 0.9

## Üretim modu
Bu sürümde `local_template` modu çalışır. Şarkı adı, sanatçı adı, tür ve dil gibi kayıtlı metadata alanlarından düzenlenebilir içerik şablonları oluşturulur. Bu özellik gerçek bir LLM/AI üretimi olarak sunulmaz.

## Üretilen içerikler
- YouTube başlığı ve açıklaması
- Anahtar kelimeler ve hashtag listesi
- Spotify playlist pitch taslağı
- Instagram açıklaması
- TikTok açıklaması
- Basın bülteni taslağı

## API
- POST /api/v1/seo/generate
- GET /api/v1/seo/plans?song_id={id}
- GET /api/v1/seo/plans/{plan_id}
- PATCH /api/v1/seo/contents/{content_id}

Her içerik kullanıcı ve şarkı ile ilişkilendirilir. Kullanıcı metinleri düzenleyebilir ve kaydedebilir. Üretilen metinler tanıtım sonucu, playlist kabulü veya dinlenme artışı garantisi vermez.

## Gerçek AI entegrasyonu
Harici AI sağlayıcısı bu aşamada bağlanmamıştır. Üretim API anahtarı, sağlayıcı seçimi, maliyet/limit yönetimi ve prompt güvenliği daha sonra adapter üzerinden eklenmelidir.
