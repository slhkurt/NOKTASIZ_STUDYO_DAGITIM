# Veritabanı

Üretim: PostgreSQL 16+. ORM: SQLAlchemy 2.x. Şema değişiklikleri Alembic migration dosyalarıyla yönetilir. Finansal alanlarda Decimal kullanılacaktır; float kullanılmayacaktır.

Migration komutları backend dizininde:
```bash
alembic upgrade head
alembic revision --autogenerate -m "describe change"
```
