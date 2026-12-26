# Event Planet

## اجرا با Docker

Docker Desktop را باز کنید. بار اول، در پوشهٔ پروژه از فایل نمونه کپی بگیرید.

```powershell
Copy-Item .env.example .env
```

در فایل `.env` برای `DJANGO_SECRET_KEY` یک کلید تصادفی قرار دهید و برای `POSTGRES_USER` و `POSTGRES_PASSWORD` نام کاربری و رمز دلخواه تعیین کنید. سپس پروژه را اجرا کنید.

```powershell
docker compose up --build
```

Migrationها هنگام راه‌اندازی اجرا می‌شوند. برنامه روی http://localhost:8000 در دسترس است.

## متغیرهای محیطی

- `DJANGO_SECRET_KEY` کلید محرمانهٔ Django و امضای JWT
- `DJANGO_DEBUG` حالت دیباگ. برای اجرای محلی مقدار `1`
- `DJANGO_ALLOWED_HOSTS` میزبان‌های مجاز با جداکنندهٔ ویرگول
- `POSTGRES_DB` نام دیتابیس
- `POSTGRES_USER` نام کاربر دیتابیس
- `POSTGRES_PASSWORD` رمز کاربر دیتابیس

## ساخت superuser

وقتی پروژه در حال اجراست، در یک ترمینال دیگر و از همان پوشه این دستور را اجرا کنید.

```powershell
docker compose exec web python manage.py createsuperuser
```

## ثبت‌نام و ظرفیت

ثبت‌نام و ظرفیت برای کل رویداد است. چون هر ثبت‌نام همهٔ مراحل را پوشش می‌دهد، ظرفیت یک‌بار در سطح رویداد بررسی می‌شود.
