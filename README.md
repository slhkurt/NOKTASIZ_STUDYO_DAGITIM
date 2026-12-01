# NOKTASIZ STÜDYO / DAĞITIM

Bağımsız sanatçılar için ücretsiz dağıtım modeli ve gelir komisyonu yaklaşımıyla geliştirilen müzik yönetim platformu.

## Teknoloji
- Frontend: React + Vite + JavaScript
- Backend: Python + FastAPI
- Database: PostgreSQL + SQLAlchemy + Alembic
- Media: Mutagen + Pillow + yerel geliştirme depolaması
- Analytics import: CSV + XLSX (openpyxl), Decimal tabanlı gelir kayıtları

## Geliştirme
```bash
cp .env.example .env
docker compose up --build
```

Frontend: http://localhost:5173  
Backend API: http://localhost:8000/api/v1  
Swagger: http://localhost:8000/docs

## Production dağıtım
Production Compose kurulumu için [docs/PRODUCTION_DEPLOYMENT.md](docs/PRODUCTION_DEPLOYMENT.md) dosyasını incele. Örnek ortam dosyası: `.env.production.example`. 2.9 sürümü PostgreSQL ve medya dosyaları için şifreli yedekleme, kontrollü geri yükleme, yedek sağlık kontrolü ve CI içinde gerçek PostgreSQL + medya geri yükleme tatbikatı içerir. İsteğe bağlı SFTP off-site kopyalama da desteklenir; ayrıntılar [Phase 2.7–2.9](docs/PHASE_2_7_BACKUP_RECOVERY.md).

## Temel API
- POST /api/v1/auth/register
- POST /api/v1/auth/login
- POST /api/v1/auth/verify-email
- POST /api/v1/auth/resend-verification
- POST /api/v1/auth/password-reset/request
- POST /api/v1/auth/password-reset/confirm
- POST /api/v1/auth/password/change
- GET /api/v1/account/export
- POST /api/v1/auth/email/change/request
- POST /api/v1/auth/email/change/confirm
- POST /api/v1/account/deletion-request
- GET /api/v1/account/deletion-request
- POST /api/v1/account/deletion-request/cancel
- GET /api/v1/admin/deletion-requests
- GET /api/v1/admin/deletion-requests/{request_id}/events
- POST /api/v1/admin/deletion-requests/{request_id}/review
- POST /api/v1/uploads/artists/{artist_id}/image
- GET /api/v1/uploads/artists/{artist_id}/image
- DELETE /api/v1/uploads/artists/{artist_id}/image
- POST /api/v1/artists
- POST /api/v1/songs
- PATCH /api/v1/songs/{song_id}
- POST /api/v1/songs/albums
- POST /api/v1/songs/{song_id}/contributors
- PATCH /api/v1/songs/{song_id}/contributors/{contributor_id}
- DELETE /api/v1/songs/{song_id}/contributors/{contributor_id}
- GET /api/v1/songs/{song_id}/contributors
- POST /api/v1/songs/{song_id}/rights
- GET /api/v1/songs/{song_id}/rights/history
- GET /api/v1/songs/{song_id}/metadata/validate
- GET /api/v1/songs/{song_id}/metadata/versions
- POST /api/v1/uploads/audio
- POST /api/v1/uploads/cover
- GET /api/v1/distribution/integration-status
- GET /api/v1/distribution/ddex/schema-status
- GET /api/v1/distribution/requests/{request_id}/jobs
- POST /api/v1/distribution/requests/{request_id}/jobs/{job_id}/requeue
- GET /api/v1/distribution/platforms
- POST /api/v1/distribution/requests
- GET /api/v1/distribution/requests
- GET /api/v1/profiles
- POST /api/v1/profiles
- POST /api/v1/profiles/{profile_id}/verification
- POST /api/v1/analytics/imports
- GET /api/v1/analytics/overview
- GET /api/v1/analytics/songs/{song_id}
- POST /api/v1/seo/generate
- GET /api/v1/seo/plans
- PATCH /api/v1/seo/contents/{content_id}
- POST /api/v1/smart-links
- GET /api/v1/smart-links
- GET /api/v1/smart-links/public/{slug}
- GET /api/v1/smart-links/public/{slug}/qr

## Şifreli yedekleme, izleme ve geri yükleme (2.7–2.9)

Production Compose normal açılışında ayrı bir yedekleme servisi başlatır. PostgreSQL dump ve medya volume'u AES-256-CBC/PBKDF2 ile şifrelenir, HMAC-SHA256 ile bütünlük doğrulaması yapılır; varsayılan olarak 24 saatte bir yedek alır ve 30 günlük yerel yedekleri tutar. Geri yükleme ayrı manuel servis ve açık onay gerektirir. İsteğe bağlı SFTP off-site kopyalama 2.8 ile eklenmiştir. 2.9 ile yedek bütünlük/yaş izleme ve CI içinde gerçek PostgreSQL + medya geri yükleme tatbikatı eklenmiştir; gerçek uzak SFTP sağlayıcısı ve üretim sunucusu doğrulaması ayrıca yapılmalıdır. [Kurulum ve kurtarma talimatları](docs/PHASE_2_7_BACKUP_RECOVERY.md).

## Yönetici hesap silme talebi incelemesi (2.6)

`admin` rolüne sahip, ayrıca güvenli biçimde yetkilendirilmiş hesaplar `/admin/deletion-requests` ekranından talepleri filtreleyebilir, gerekçeli karar verebilir ve değiştirilemeyen olay geçmişini görüntüleyebilir. Backend her uç noktada `admin` rolünü kontrol eder; normal kullanıcılar 403 alır. Kullanıcı talebi, iptal ve yönetici kararı ayrı denetim olayları olarak saklanır. Yönetici kararı yalnızca talebi `reviewed_approved` (manuel hukuki/operasyonel incelemeye yönlendirildi) veya `reviewed_rejected` durumuna geçirir; hiçbir hesap, şarkı, sanatçı, hakediş, telif veya mali kayıt silinmez. Yönetici rolü kayıt ekranından verilemez; güvenilir operatör tarafından veritabanında, kimliği doğrulanmış yönetici hesabına açıkça atanmalıdır. Kurulum ve güvenlik notları: [Phase 2.6 dokümanı](docs/PHASE_2_6_ADMIN_DELETION_REVIEW.md).

## Hesap yaşam döngüsü ve sanatçı profil görselleri (2.5)

E-posta değişikliği mevcut şifreyle başlatılır; yeni adrese tek kullanımlık, süreli doğrulama bağlantısı gönderilir. Adres yalnızca bağlantı onaylandığında güncellenir ve tüm refresh oturumları iptal edilir. Sanatçı profil görselleri JPG/PNG/WEBP kabul eder, 5 MB ve piksel sınırlarına tabidir, 512×512 JPEG olarak normalize edilir ve yalnızca profil sahibinin oturumuyla görüntülenebilir. Hesap silme özelliği doğrudan silme yapmaz: şifre ve açık onay metniyle inceleme talebi oluşturur; bekleyen talep kullanıcı tarafından iptal edilebilir. Finansal, telif ve denetim kayıtları için saklama/inceleme politikası belirlenmeden fiziksel silme yapılmaz.

## Analytics rapor biçimi
CSV/XLSX ilk sayfasında şu kolonlar beklenir: `ISRC,date,streams,gross_revenue,currency`. Rapor satırları kullanıcının kendi şarkılarına ait ISRC ile eşleştirilir. Eşleşmeyen/bozuk satırlar hata olarak raporlanır; geçerli satırlar içe aktarılabilir. Aynı platform ve kullanıcı için aynı dosyanın SHA-256 özeti ikinci kez içe aktarılamaz.

Gelir alanları Decimal/Numeric olarak saklanır. Para birimleri birbirine çevrilmez ve dinlenme başına sabit gelir varsayılmaz. Analitik endpoint'leri kaynak rapordaki brüt gelirleri döndürür; bunlar net hakediş veya ödeme değildir.

## Migration ve test
```bash
alembic upgrade head
pytest
```

## Sürüm durumu
- 0.1: React/Vite + FastAPI + PostgreSQL/Docker altyapısı, health uç noktaları ve CI.
- 0.2: Argon2id parola hashleme, JWT access token, HttpOnly refresh cookie rotasyonu, kullanıcı oturumları ve sahiplik kontrollü çoklu sanatçı profilleri.
- 0.3: Şarkı taslak kataloğu, durum filtreleri, şarkı CRUD ve dashboard API.
- 0.4: WAV/FLAC/MP3/M4A yükleme, SHA-256, Mutagen metadata, kare kapak doğrulama/normalize etme, sahiplik kontrollü dosya erişimi ve React yükleme ekranı.
- 0.5: Albüm/EP, genişletilmiş müzik metadata, ISRC/UPC biçim doğrulaması, katkıcılar, telif beyanı, metadata doğrulama ve sürüm geçmişi.
- 0.6: Platform kataloğu, adapter tabanlı iç inceleme kuyruğu, platform bazlı durum, idempotency, iptal ve olay geçmişi.
- 0.7: CSV/XLSX rapor içe aktarma, ISRC eşleştirme, SHA-256 mükerrer rapor kontrolü, günlük dinlenme metrikleri ve para birimi bazlı brüt gelir analitiği.
- 0.8: Sanatçı başına Spotify/Apple/YouTube/TikTok/Meta profil bağlantıları, platform alan adı doğrulaması, sahiplik kontrollü profil yönetimi ve manuel doğrulama takibi.
- 0.9: Şarkı metadata verisinden yerel şablonlarla YouTube SEO, playlist pitch, Instagram/TikTok metni ve basın bülteni üretimi; düzenleme ve kaydetme.
- 1.0: Platform bazlı Smart Link, herkese açık yönlendirme sayfası, tıklama sayacı ve QR kodu.
- 1.1: Kaynak gelir raporları için komisyon oranı snapshot'ı, para birimi bazlı sanatçı payı hesaplama defteri, hesaplama geçmişi ve kullanıcı sahipliği kontrolleri.
- 1.2: Tek kullanımlık e-posta doğrulama ve şifre sıfırlama token'ları, SMTP adaptörü, doğrulama zorunluluğu (production), şifre sıfırlamada tüm oturumların iptali ve hesap kurtarma arayüzleri.
- 1.3: Production Docker imajları, non-root backend, Nginx reverse proxy, healthcheck'ler, production Compose dosyası, production ayar doğrulaması ve CI container build.
- 1.4: Yetkili dağıtım ortağı yapılandırma hazırlığı, güvenli durum API'si, gizli anahtarların UI'dan ayrılması, sandbox/production ayrımı ve sanatçı panelinde bağlantı hazırlık merkezi.
- 1.5: Yayın hazırlık kontrolü, iç metadata manifesti ve ERN taslak oluşturma.
- 1.6: DDEX ERN taslak üretimi ve entegrasyon hazırlığı.
- 1.7: ISRC/UPC kayıt defteri ve kalıcı iç dağıtım işi kuyruğu.
- 1.8: Yerel, ağ erişimi kapalı DDEX XSD doğrulama servisi, ayrı preflight worker, kuyruk hata durumları, tekrar kuyruğa alma, Docker worker servisi ve sanatçı paneli doğrulama görünümü.

- 2.9: Yedek yaşı ve HMAC bütünlük sağlık kontrolü, Docker healthcheck, SFTP uzak kopya varlık kontrolü ve gerçek PostgreSQL + medya restore entegrasyon tatbikatı.
- 2.8: 2.7 şifreli yedekleme altyapısına isteğe bağlı, host-key pinning kullanan SFTP off-site kopyalama ve CI protokol testleri.
- 2.7: PostgreSQL + medya volume'u için otomatik, şifreli ve HMAC doğrulamalı yedekleme; açık onaylı manuel geri yükleme.
- 2.6: Yönetici rolü korumalı hesap silme talebi kuyruğu, gerekçeli inceleme kararları ve append-only denetim olayları; otomatik silme yok.
- 2.5: Yeni e-posta adresini doğrulamalı değiştirme, özel sanatçı profil fotoğrafı yükleme ve iptal edilebilir hesap silme inceleme talebi.
- 2.4: Oturumları iptal ederek güvenli parola değiştirme, sanatçı kataloğu/iş akışları/gelir ve telif kayıtları için kimlik doğrulamalı JSON hesap dışa aktarımı; gizli token ve özel depolama yollarının dışarıda tutulması.

## Hesap güvenliği ve veri taşınabilirliği (2.4)

Sanatçı panelindeki **Hesap güvenliği ve verilerim** alanından mevcut şifre doğrulanarak parola değiştirilebilir. Parola güncellemesinde tüm refresh oturumları iptal edilir ve kullanıcı yeniden giriş yapar. **Verilerimi indir** uç noktası sanatçı profillerini, şarkı metadata ve varlık bilgilerini, hak/telif geçmişini, royalty paylarını, itirazları, dağıtım iş akışlarını, platform metriklerini, gelir raporlarını, SEO ve Smart Link verilerini JSON olarak dışa aktarır. Parola hashleri, oturumlar, e-posta/davet tokenları ve özel depolama anahtarları dışarı aktarılmaz. Bu özellik hesap silme işlemi değildir; yasal saklama yükümlülükleri ve üçüncü tarafların bağımsız kayıtları bu dışa aktarımın kapsamı dışındadır.

## Dağıtım ortağı yapılandırması (1.4)

DISTRIBUTION_PROVIDER_CODE, DISTRIBUTION_PROVIDER_API_BASE_URL, DISTRIBUTION_PROVIDER_API_TOKEN ve DISTRIBUTION_PROVIDER_WEBHOOK_SECRET yalnızca sunucu ortamında veya secret manager içinde tutulmalıdır. Dört alan birlikte verilmelidir; production ortamında API adresi HTTPS olmalı ve kimlik bilgileri en az 32 karakter olmalıdır. GET /api/v1/distribution/integration-status kullanıcıya yalnızca yapılandırma bayraklarını ve hazırlık durumunu döndürür; hiçbir sırrı döndürmez.

Bu sürümde vendor-specific API adapter, gerçek release submission ve webhook doğrulama/işleme etkin değildir. Partner kodu ve API sözleşmesi seçilmeden rastgele endpoint veya imza formatı varsayılmaz. Kimlik bilgileri girilmiş olsa bile canlı teslimat açılmaz; önce resmi partner dokümanı, sandbox testleri, durum eşlemesi, retry/idempotency ve webhook güvenlik incelemesi tamamlanmalıdır.

## Açık kaynak ve DDEX değerlendirmesi

Stardust Distro (MIT lisanslı, Vue/Firebase tabanlı) referans proje olarak incelenmiştir. Mevcut React/FastAPI/PostgreSQL mimarisi korunur; upstream kodu bu aşamada kopyalanmaz. Mimari uyum, Alpha olgunluk seviyesi ve DDEX lisans koşulları nedeniyle yalnızca uygun tasarım fikirleri değerlendirilir. Ayrıntı: [Açık kaynak değerlendirmesi ve DDEX entegrasyon kararı](docs/OPEN_SOURCE_AND_DDEX_EVALUATION.md). Ticari DDEX kullanımı için gerekli Implementation Licence alınmadan canlı ERN dağıtımı etkinleştirilmez.

## Bilinen sınırlar
0.6 iç inceleme talebi gerçek platform teslimatı değildir. Yetkili dağıtım ortağı ve partner API erişimi bulunmamaktadır. Analitik raporları kullanıcı tarafından sağlanan kaynak dosyalardan gelir; otomatik Spotify/Apple/Meta rapor API bağlantısı yoktur. Dosyalar yerel depolamadadır; üretim için S3, resumable upload ve virüs taraması gerekir. Finansal veriler brüt rapor satırları ve komisyon sonrası tahmini sanatçı payıdır; vergiler, stopaj, işlem masrafları ve ödemeler hesaplanmaz. 1.1 geliştirme komisyon varsayılanı %15'tir ve üretimde imzalı sözleşmeye göre ayarlanmalıdır. SMTP_HOST, SMTP_FROM_EMAIL ve ilgili kimlik bilgileri tanımlanmadan üretim e-postaları gönderilemez. E-posta doğrulama/şifre sıfırlama akışları SMTP yapılandırmasına bağlıdır. Production Docker/Compose altyapısı ve yerel şifreli yedekleme sidecar'ı hazırlanmıştır ancak canlı sunucuya dağıtım, gerçek SFTP sunucusuna off-site yedek replikasyonu ve üretim sunucusunda restore tatbikatı yapılmamıştır. CI içinde izole gerçek PostgreSQL + medya backup/restore testi çalışır. SFTP kodu yapılandırma ile etkinleşir; sunucu/anahtar/uzak dizin ayarlanmadan aktarım gerçekleşmez. Gerçek domain, TLS reverse proxy, SMTP hesabı, yedekleme ve güvenli secret yönetimi operatör tarafından yapılandırılmalıdır. Ürün üretime hazır sertifikasyonu almış değildir.

Detaylı sürüm notları: [Phase 1.9 — Katkıcı kredileri ve hak beyanı geçmişi](docs/PHASE_1_9_CONTRIBUTORS_AND_RIGHTS_HISTORY.md).

## Phase 2.5 — Hesap yaşam döngüsü
- Mevcut şifre doğrulaması ve yeni adrese tek kullanımlık e-posta doğrulama bağlantısıyla e-posta değiştirme; onaydan sonra refresh oturumlarını iptal etme.
- Sanatçı profil fotoğrafı yükleme, JPEG normalizasyonu, boyut/piksel sınırı, sahiplik kontrollü görüntüleme ve silme.
- Şifre ve açık metin onayı gerektiren, kullanıcı tarafından iptal edilebilir hesap silme talebi. Bu sürüm hesabı veya katalog/mali kayıtları fiziksel olarak silmez.
- Ayrıntılar: [Phase 2.5 dokümanı](docs/PHASE_2_5_ACCOUNT_LIFECYCLE.md).

## Phase 1.9 — Katkıcı kredileri ve hak beyanı geçmişi
- Şarkı katkıcılarını ekleme, listeleme, güncelleme ve silme API'leri.
- Katkıcı kredilerinin iç dağıtım manifestine ve ERN taslağındaki SoundRecording Contributor referanslarına aktarılması.
- Her telif/dağıtım beyanı kabulünde değiştirilemeyen yeni bir geçmiş kaydı oluşturulması.
- Sanatçı panelinde katkıcı yönetimi ve son hak beyanlarının görüntülenmesi.
- Bu veriler ERN 4.3.2 taslağına aktarılır; XSD ve hedef DSP yayın profili uygunluğu ayrıca doğrulanmalıdır.

## Phase 2.0 — Eser bazlı gelir paylaşımı
- Şarkı bazında katkıcı/hak sahibi paylarını yüzde veya baz puanla tanımlama.
- Pay toplamı %100'ü aşamaz; tanımlanmayan bakiye katalog sahibinde kalır.
- Rapor hesaplaması sırasında komisyon sonrası sanatçı payı üzerinden kişi bazlı dağıtım.
- Her hesaplama satırında pay sahibi, rol, oran, para birimi ve tutar snapshot olarak saklanır.
- Sonradan değiştirilen anlaşmalar geçmiş hesaplamaları değiştirmez.
- Bu modül hak sahipliğini doğrulamaz, ödeme talimatı veya banka transferi oluşturmaz.
Detaylar: docs/PHASE_2_0_ROYALTY_SPLITS.md


## Phase 2.1 — İş birlikçi onayı

Davet bağlantısı uygulama kök adresindeki `royalty_invite` sorgu parametresini taşır; alıcı önce oturum açar, ardından panelde kabul veya ret işlemini tamamlar.

Şarkı bazında iş birlikçi telif payı davetleri, doğrulanmış e-posta hesabıyla açık kabul/ret, 7 günlük davet süresi, iptal ve davet geçmişi eklendi. Bekleyen davet payları %100 pay sınırında rezerve edilir. Hakediş CSV dökümü tahmini dahili kayıt niteliğindedir; ödeme belgesi değildir. Ayrıntılar: [Phase 2.1 dokümanı](docs/PHASE_2_1_ROYALTY_INVITATIONS.md).


## Phase 2.2 — Telif payı uyuşmazlık yönetimi
- Şarkı sahibi, eser bazında telif payı uyuşmazlığı kaydı açabilir.
- Kabul edilmiş davet üzerinden eşleşen iş birlikçi kendi payı için itiraz başlatabilir.
- Taraflar kayıt ve işlem geçmişini görebilir; karşı taraf yanıt ekleyebilir.
- Katalog sahibi sonuç notu kaydedebilir; açan taraf açık kaydı geri çekebilir.
- Her işlem ayrı olay kaydı olarak saklanır; olay geçmişi için güncelleme/silme API'si sunulmaz.
- Pay veya davet değişikliklerinde sürümlenmiş telif anlaşması JSON anlık görüntüleri tutulur; önceki sürümler salt okunur olarak listelenir.
- Bu iş akışı hukuki karar, arabuluculuk/tahkim, imzalı sözleşme veya otomatik hak/pay değişikliği değildir.
Ayrıntılar: [Phase 2.2 dokümanı](docs/PHASE_2_2_ROYALTY_DISPUTES.md).


## Phase 2.3 — Sanatçı hesabı ve profil yönetimi
- Sanatçı adı, biyografi, müzik türü, ülke ve dil bilgilerinin sanatçı panelinden güncellenmesi.
- Sanatçı profili silme işlemi; mevcut API sahiplik kontrolü korunur.
- Spotify, Apple Music, YouTube Music, TikTok ve Meta sanatçı profil bağlantılarını panelden düzenleme ve silme.
- Platform profili silme API'si ve kullanıcı sahipliği regresyon testleri.
- Platform doğrulaması yalnızca resmi platform sürecinde tamamlanır; uygulama doğrulanmış statüsü üretmez.
- Profil fotoğrafı, kullanıcı e-postası değişikliği, KYC, IBAN ve gerçek ödeme/para transferi bu sürümde etkin değildir.


## Phase 3.0 — Central Operations Overview

Administrator-only read-only operations dashboard is available at `/admin/operations`. It reports API/database availability, media storage capacity, backup archive presence/age, internal distribution queue counts, failed job summaries, failed analytics imports, and recent distribution event metadata. The backend mounts the encrypted backup volume read-only for metadata inspection. Cryptographic backup verification remains the backup container healthcheck's responsibility. Queue state does not represent confirmed DSP delivery. Worker heartbeats and external alert delivery are not configured in this phase.


## Phase 3.2 — Personal Distribution

The product is now documented for a private single-owner artist workspace. Set `SINGLE_USER_MODE=true` and `SINGLE_USER_EMAIL` in the private production environment; the configured email can create the first account and registration closes after that account exists. The authenticated RouteNote handoff endpoint `GET /api/v1/distribution/songs/{song_id}/routenote-package` creates a ZIP with a compatible FLAC/MP3 master, 3000×3000 JPEG artwork and metadata reference sheets. This is a preparation package only: the artist must submit the release manually through RouteNote's website. No external DSP delivery is claimed. See `docs/PHASE_3_2_PERSONAL_DISTRIBUTION.md`.


## Android ana ekrana yükleme (PWA)

Frontend, HTTPS üzerinde yayınlandığında PWA olarak kurulabilir. Android Chrome'da uygulama adresini açıp tarayıcı menüsünden **Uygulamayı yükle** veya **Ana ekrana ekle** seçeneğini kullan. Bu bir APK değildir; tarayıcı tabanlı kurulumdur. Service worker yalnızca uygulama kabuğunu ve derlenmiş statik varlıkları önbelleğe alır; kimlik doğrulama/API yanıtları çevrimdışı saklanmaz. Müzik yükleme ve RouteNote paket oluşturma için internet bağlantısı gerekir. RouteNote bağlantısı kullanıcıyı resmi siteye yönlendirir; şifre uygulamaya kaydedilmez ve yayın gönderimi kullanıcı tarafından RouteNote ekranında tamamlanır.
