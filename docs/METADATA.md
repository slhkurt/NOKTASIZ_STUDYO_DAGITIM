# Yayın metadata ve telif beyanları — 0.5

## Katalog
- Albüm ve EP kayıtları sanatçıya bağlanır.
- Şarkılar isteğe bağlı albümle ilişkilendirilir.
- Single/EP/Album türü, alternatif ad, tür/alt tür, dil, sözler, yayın tarihi ve zaman dilimi tutulur.
- Besteci, söz yazarı, prodüktör, label, telif sahibi, ℗ ve © alanları desteklenir.
- Orijinal yayın tarihi, kayıt dili ve versiyon bilgisi saklanır.
- ISRC 12 karakterli biçim kontrolünden, UPC/EAN 12 veya 13 haneli sayısal biçim kontrolünden geçer. Sistem kod üretmez.

## Katkıda bulunanlar
Song contributors tablosu sanatçı/katkıcı adını, rolünü ve sıralamasını saklar. Desteklenen roller composer, lyricist, producer, performer, featuring, arranger ve remixer'dır.

## Telif beyanı
Kullanıcı şarkı başına eser sahipliği, dağıtım yetkisi, sample izinleri ve beat lisansı beyanlarını onaylar. Kabul edilen sözleşme sürümü, kullanıcı ve zaman damgası kaydedilir. Bu kayıt hukuki inceleme veya belge doğrulamasının yerine geçmez.

## Metadata sürüm geçmişi
Şarkı oluşturulduğunda ilk metadata snapshot'ı, her metadata güncellemesinde yeni snapshot oluşturulur. Sürümler API üzerinden okunabilir; uygulama API'sinde geçmiş kayıtları değiştirme/silme uç noktası yoktur.

## Ön doğrulama
`GET /api/v1/songs/{song_id}/metadata/validate` alan eksiklerini ve dosya/telif beyanı durumunu döndürür. Bu sonuç dağıtım ortağı veya platform onayı değildir. Gerçek teslim öncesi partnerin spesifik metadata gereksinimleri ayrıca uygulanmalıdır.
