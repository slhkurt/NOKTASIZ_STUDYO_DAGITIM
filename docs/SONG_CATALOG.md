# Şarkı kataloğu — 0.3

- GET /api/v1/songs?status=draft
- POST /api/v1/songs
- GET /api/v1/songs/{id}
- PATCH /api/v1/songs/{id}
- DELETE /api/v1/songs/{id}
- GET /api/v1/dashboard/overview

Şarkı kayıtları kullanıcıya ait sanatçı profiline bağlanır. Listeleme, okuma, düzenleme ve silme işlemleri sanatçı sahipliği üzerinden izole edilir. Yeni kayıtlar taslak durumunda açılır. ISRC alanı yalnızca yetkili kaynak tarafından verildiğinde kaydedilmelidir; sistem otomatik kod üretmez.

Dinlenme ve gelir alanları henüz veri kaynağı bulunmadığı için kullanılabilir değildir; API bu durumu açıkça bildirir.
