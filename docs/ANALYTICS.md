# Analitik ve rapor içe aktarma — 0.7

## Kaynak dosya biçimi
CSV ve XLSX dosyalarının ilk sayfasında aşağıdaki alanlar bulunmalıdır:
- `ISRC`: 12 karakterli kayıt kodu
- `date`: YYYY-MM-DD
- `streams`: negatif olmayan tam sayı
- `gross_revenue`: negatif olmayan ondalık tutar
- `currency`: üç harfli ISO para birimi kodu (ör. USD, EUR, TRY)

Desteklenen başlık eş anlamları: recording_code, report_date, metric_date, plays, stream_count, revenue, amount, currency_code.

## İçe aktarma
- Dosya üst sınırı 25 MB.
- Kullanıcı yalnızca kendi kataloğundaki ISRC kodlarına eşleşen şarkıları içe aktarabilir.
- Satır hataları job kaydında tutulur; geçerli satırlar partial durumunda içe aktarılabilir.
- Aynı kullanıcı/platform/dosya SHA-256 özeti yeniden içe aktarılamaz.
- Platform ve tarih bazında stream metrikleri biriktirilir.
- Gelirler Numeric(18,6)/Decimal olarak saklanır.

## API
- POST /api/v1/analytics/imports
- GET /api/v1/analytics/imports
- GET /api/v1/analytics/overview
- GET /api/v1/analytics/songs/{song_id}

## Finansal yorum
Raporlardaki tutarlar brüt kaynak değerleridir. Farklı para birimleri birleştirilmez veya çevrilmez. Dinlenme başına sabit gelir tahmini yapılmaz. Net dağıtılabilir gelir, komisyon, sanatçı payı ve ödemeler 1.1 finans modülüne aittir.
