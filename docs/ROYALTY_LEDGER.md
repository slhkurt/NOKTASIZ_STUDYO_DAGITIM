# Hakediş hesaplama defteri — 1.1

## Amaç
Dağıtım ortağından alınan rapordaki brüt tutarı, yapılandırılmış komisyon oranıyla ayırıp sanatçı payını kaynak para birimi cinsinden hesaplamak. Bu modül banka ödemesi, vergi hesabı veya kesinleşmiş alacak üretmez.

## Oran yapılandırması
- Ortam değişkeni: `ROYALTY_COMMISSION_RATE_BPS`
- Birim: basis points (10.000 = %100, 1.500 = %15)
- Geliştirme varsayılanı: 1.500 bps (%15)
- Üretim ortamında oran, imzalı sanatçı sözleşmesi ve şirket onayıyla belirlenmelidir.
- Uygulama başlangıcında 0–10.000 aralığı dışındaki oranlar reddedilir.

## Hesaplama
Her kaynak rapor satırı için:
- Brüt gelir: kaynak rapordaki tutar
- Komisyon: brüt gelir × oran; 6 ondalık basamakta HALF_UP yuvarlama
- Sanatçı payı: brüt gelir − komisyon

Tutarlar para birimi bazında gruplanır. USD, EUR, TRY gibi farklı para birimleri birbirine çevrilmez.

## API
- `GET /api/v1/analytics/reports`: kullanıcıya ait gelir raporları ve hesaplama durumu
- `POST /api/v1/analytics/reports/{report_id}/calculate-royalties`: rapor için tek seferlik hesaplama
- `GET /api/v1/analytics/royalties`: kullanıcının hesaplama geçmişi
- `GET /api/v1/analytics/royalties/{calculation_id}`: hesaplama ve satır dökümü

## Denetim ve tekrar çağrısı
Her rapor için tek bir hesaplama kaydı tutulur. Komisyon oranı hesaplama anında snapshot olarak saklanır. Aynı rapor için endpoint yeniden çağrılırsa mevcut hesaplama döndürülür; oran değişmiş olsa bile otomatik yeniden hesaplanmaz.

## Sınırlar
- `estimate` yalnızca tahmini hesaplama durumudur.
- Vergi, stopaj, ödeme işlem ücreti, chargeback, iade, kur farkı ve diğer sözleşmesel kesintiler dahil değildir.
- Net ödenebilir bakiye, fatura, ödeme emri veya banka transferi oluşturulmaz.
- Gerçek partner settlement dosyaları ve sözleşmeye özel oran yönetimi henüz entegre değildir.
