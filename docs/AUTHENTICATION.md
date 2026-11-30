# Kimlik doğrulama — 0.2

- Kayıt: POST /api/v1/auth/register
- Giriş: POST /api/v1/auth/login
- Oturum yenileme: POST /api/v1/auth/refresh
- Çıkış: POST /api/v1/auth/logout
- Mevcut kullanıcı: GET /api/v1/auth/me

Parolalar pwdlib Argon2id ile hashlenir. Access token kısa ömürlü JWT'dir. Refresh token HttpOnly cookie olarak iletilir; veritabanında ham token değil SHA-256 özeti saklanır. Yenilemede eski oturum iptal edilir ve yeni refresh token oluşturulur.

E-posta doğrulama ve parola sıfırlama için henüz e-posta sağlayıcısı bağlanmamıştır; hesaplar doğrulanmamış olarak açılır. Üretimde SECRET_KEY güçlü ve gizli bir değer olmalı, HTTPS kullanılmalıdır.
