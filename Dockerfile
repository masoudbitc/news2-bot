# استفاده از نسخه سبک و رسمی پایتون
FROM python:3.11-slim

# تنظیم محیط کاری داخل کانتینر
WORKDIR /app

# جلوگیری از نوشتن فایل‌های .pyc و فعال‌سازی خروجی مستقیم لاگ‌ها
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# کپی کردن فایل نیازمندی‌ها و نصب کتابخانه‌ها
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# کپی کردن تمام فایل‌های پروژه به داخل کانتینر
COPY . .

# باز کردن پورت برای وب‌سرور Flask
EXPOSE 8080

# دستور اجرای ربات (اگر اسم فایل شما چیز دیگری مثل tech_bot.py است، آن را تغییر دهید)
CMD ["python", "bot.py"]
