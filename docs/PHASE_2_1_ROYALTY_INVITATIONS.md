# Phase 2.1 — İş birlikçi telif payı davetleri ve açık rıza

## Kapsam
- Katalog sahibi, şarkı bazında iş birlikçiye e-posta adresi, görünen ad, rol ve baz puan üzerinden pay daveti gönderir.
- Davetler 7 gün geçerlidir; veritabanında ham token değil SHA-256 özeti saklanır.
- E-posta gönderimi mevcut SMTP servisi üzerinden yapılır. SMTP kullanılamıyorsa davet kaydı yine oluşturulur ve katalog sahibine paylaşılabilir bağlantı döner.
- Kabul yalnızca davet adresiyle aynı, e-postası doğrulanmış kullanıcı hesabından yapılabilir.
- Kabul veya ret açık bir kullanıcı işlemi gerektirir. Kabul, şarkının güncel royalty split listesine kayıt ekler.
- Bekleyen davet payları kullanılabilir paydan rezerve edilir; hem yeni davetler hem de manuel pay ekleme toplamı %100'ün üzerine çıkaramaz.
- Katalog sahibi bekleyen daveti iptal edebilir. Kabul, ret, iptal ve süre aşımı durumları davet kaydında saklanır.
- Bir davet yalnızca bir kez yanıtlanabilir; tekrar kullanım reddedilir.

## API
- `POST /api/v1/royalty-invitations/songs/{song_id}/royalty-invitations`
- `GET /api/v1/royalty-invitations/songs/{song_id}/royalty-invitations`
- `DELETE /api/v1/royalty-invitations/songs/{song_id}/royalty-invitations/{invitation_id}`
- `POST /api/v1/royalty-invitations/respond`

## Veri ve güvenlik
- Migration: `0016_royalty_split_invitations`
- Davet tokenları tahmin edilemeyecek rastgele değerlerdir; yalnızca hash saklanır.
- E-posta doğrulaması ve oturum açma zorunludur; davet başka bir hesaptan yanıtlanamaz.
- Kullanıcıya gönderilen bağlantı `PUBLIC_APP_URL` üzerinden oluşturulur.
- Süresi dolan davetler listelenirken veya yanıtlanırken `expired` durumuna geçirilir.
- Şarkı satırı kilidi, davet oluşturma ve kabul sırasında pay rezervasyonlarının eşzamanlı olarak aşılmasını önlemeye yardımcı olur.

## Sınırlar

Davet payı, manuel split kayıtlarıyla aynı şarkı düzeyindeki %100 tahsis kontrolüne tabidir.
- Bu özellik hukuki hak sahipliğini, sözleşmenin geçerliliğini, kimlik/KYC durumunu veya vergi yükümlülüklerini doğrulamaz.
- Kabul edilen paylar yalnızca dahili hakediş hesaplamasında kullanılır; banka hesabı, ödeme talimatı veya otomatik ödeme oluşturulmaz.
- Gelir/hakediş tutarları içe aktarılan platform raporlarından türetilen tahminlerdir; DSP tarafından onaylanmış ödeme belgesi değildir.
- Gerçek DSP teslimatı veya harici platform API erişimi sağlamaz.

## İşletim

Davet durumları API ve sanatçı çalışma alanında aynı kayıt üzerinden görüntülenir; yanıt sonrası bağlantı tek kullanımlıktır.
- Migration uygulamak için standart dağıtım adımında `alembic upgrade head` çalıştırılır.
- Gerçek e-posta gönderimi için `SMTP_HOST`, `SMTP_FROM_EMAIL` ve ilgili SMTP kimlik bilgileri; doğru bağlantı için `PUBLIC_APP_URL` yapılandırılmalıdır.
