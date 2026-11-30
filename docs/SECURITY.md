# Güvenlik

- Gizli anahtarlar yalnızca ortam değişkenlerinden alınır.
- .env kaynak kontrolüne eklenmez.
- CORS izin listesi yapılandırılabilir ve yereldir.
- Kullanıcı verilerinde sahiplik kontrolü zorunludur.
- Üretime çıkmadan önce secure cookie, token rotasyonu, rate limit, CSRF, dosya tarama ve secrets yönetimi tamamlanmalıdır.
