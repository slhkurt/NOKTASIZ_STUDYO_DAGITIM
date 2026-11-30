# Açık kaynak değerlendirmesi ve DDEX entegrasyon kararı

## Karar özeti

NOKTASIZ STÜDYO'nun mevcut React + FastAPI + PostgreSQL mimarisi korunur. Stardust Distro, MIT lisanslı bir referans proje olarak incelenmiştir; mevcut uygulamanın yerine taşınmayacak ve Firebase/Vue tabanlı tam yığın kodu doğrudan kopyalanmayacaktır.

Upstream proje: https://github.com/daddykev/stardust-distro

## Stardust Distro incelemesi

- Depo LICENSE dosyası MIT lisansıdır. Yeniden kullanımda telif ve lisans bildirimi korunmalıdır.
- package.json sürümü 1.0.5 ve depo README'sindeki durum rozeti Alpha olarak işaretlenmiştir.
- Teknoloji yığını Vue 3, Firebase Auth/Firestore/Storage ve Firebase Functions v2'dir.
- Bu yapı mevcut FastAPI, SQLAlchemy ve PostgreSQL sistemimizle doğrudan uyumlu değildir; komple taşımak çift kimlik doğrulama, çift veri modeli ve operasyonel karmaşıklık yaratır.
- Proje README'si ERN üretimi, teslimat protokolleri, katalog ve test özellikleri beyan ediyor. Bu iddialar upstream kodu, testleri, bağımlılıkları ve gerçek DSP sözleşmeleri ayrıca denetlenmeden üretim kabiliyeti kabul edilmez.
- Bu aşamada upstream kodu kopyalanmamıştır. İhtiyaç duyulan DDEX/teslimat sınırları mevcut backend içinde bağımsız modüller olarak uygulanacaktır.

## DDEX uyumluluğu ve lisans kapısı

DDEX'in güncel ERN baseline standardı 4.3.2'dir. DDEX, ilk kez uygulama geliştirenlerin en güncel standardı kullanmasını ve canlıya geçmeden önce DDEX Implementation Licence edinmesini açıkça belirtir. DDEX'in resmî kaynaklarına göre standartlar ücretsizdir; Implementation Licence için DDEX üyeliği gerekmez.

Kaynaklar:
- https://kb.ddex.net/implementing-each-standard/electronic-release-notification-message-suite-%28ern%29/
- https://kb.ddex.net/reference-material/standards-specifications/\n- https://kb.ddex.net/about-ddex-standards/ddex-standards/
- https://kb.ddex.net/implementing-each-standard/best-practices-for-all-ddex-standards/guidance-on-xml-issues/locations-of-xsds/

Implementation Licence ücretsizdir; ancak lisans başvurusunun tamamlanması DDEX standardını kullanma koşuludur. Bu lisans, DSP/aggregator erişimi, ticari kabul, kimlik bilgileri veya teslimat uç noktası sağlamaz. İlgili DSP'nin teknik ve ticari onboarding süreci ayrıca tamamlanmalıdır.

## Uygulama planı

1. Mevcut katalog ve metadata modelini koru; DDEX alan eşlemesini ayrı bir katmanda tanımla.
2. DDEX ERN 4.3.2 için message/profile/AVS kurallarını lisans ve partner profili netleştikten sonra uygula.
3. XML üretimini XSD ve profil iş kurallarıyla doğrula; yalnızca iyi biçimlenmiş XML üretmek DDEX uyumluluğu anlamına gelmez.
4. DSP/aggregator teslimatını vendor adapter arayüzü arkasında tut. Her adapter yalnızca resmi partner API/FTP/SFTP sözleşmesiyle etkinleştirilsin.
5. Sandbox teslimat, idempotency, retry/backoff, webhook imza doğrulama, replay koruması ve audit event testleri geçmeden canlı teslimatı açma.
6. Partner erişimi alınana kadar uygulama yalnızca iç inceleme ve test paketleri üretir; Spotify/Apple/YouTube/Meta'ya teslimat yaptığını iddia etmez.

## Mevcut 1.4 kapsamı

1.4 sürümünde güvenli entegrasyon durumu endpoint'i ve arayüzü bulunur. API adapter, canlı release submission ve webhook işleme etkin değildir. RouteNote yalnızca potansiyel bir ticari adaydır; API erişimi veya partner onayı alınmış değildir.
