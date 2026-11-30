# Dağıtım mimarisi — 0.6

## Adapter yaklaşımı
`DistributionAdapter` sağlayıcı davranışını izole eder. Şimdilik yalnızca `InternalReviewAdapter` kayıtlıdır. Bu adapter bir talebi NOKTASIZ personel inceleme kuyruğuna alır; müzik platformlarının API'lerine çağrı yapmaz.

Yeni bir yetkili partner eklendiğinde partnerin resmi teknik belgeleri, kimlik doğrulaması, teslim formatı, hata kodları, webhook doğrulaması ve raporlama şartları incelenerek ayrı adapter yazılmalıdır.

## Desteklenen katalog
- Spotify
- Apple Music
- YouTube Music
- TikTok
- Instagram / Facebook Music (Meta)

Platform kaydı bulunması, o platforma teslimat yetkisi veya entegrasyonu olduğu anlamına gelmez.

## İş akışı
1. Kullanıcı şarkı ve sanatçı sahipliğini doğrular.
2. Metadata, master ses, kapak ve telif beyanı kontrol edilir.
3. Kullanıcı hedef platformları seçer.
4. Idempotency anahtarı ile tek dağıtım talebi oluşturulur.
5. Her platform için ayrı iç inceleme kaydı açılır.
6. Olay geçmişi ve durumlar saklanır.
7. Kullanıcı iç inceleme bekleyen talebi iptal edebilir.

## Durumların anlamı
`pending_review`: NOKTASIZ iç incelemesi bekleniyor. Platforma gönderilmedi.  
`cancelled`: Kullanıcı iç inceleme talebini iptal etti.

Bu sürümde `submitted`, `processing`, `approved` veya `live` durumu otomatik oluşturulmaz. Harici release ID ve platform URL alanları boş kalır.

## Idempotency
Aynı kullanıcı aynı idempotency anahtarı ve aynı şarkı/platform listesiyle yeniden istek gönderirse önceki talep döndürülür. Aynı anahtar farklı içerik için kullanılırsa 409 Conflict verilir.

## Gerçek partner için açık işler
- Yetkili dağıtım ortağı ve imzalı sözleşme
- Partner API erişimi ve gizli anahtar yönetimi
- Resmi metadata ve ses teslim formatı eşlemesi
- Partner webhook imza doğrulaması
- Platform bazlı hata/yeniden deneme politikası
- Harici release ID ve doğrulanmış yayın URL'leri
- Partner raporlarından telif/analitik aktarımı
