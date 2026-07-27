import os
import re
import time
import threading
import requests
import feedparser
from bs4 import BeautifulSoup
from flask import Flask
from deep_translator import GoogleTranslator

# ---- 1. وب‌سرور برای Render و UptimeRobot ----
app = Flask(__name__)

@app.route('/')
def home():
    return "Science & Tech News Bot is active!"

def run_flask():
    port = int(os.getenv("PORT", 8080))
    app.run(host="0.0.0.0", port=port)

# ---- 2. تنظیمات تلگرام ----
TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "-100XXXXXXXXXX") # آدرس یا آیدی کانال جدید شما

# ---- 3. فیدهای تخصصی گوگل نیوز (علم و تکنولوژی) ----
TECH_FEEDS = {
    "🤖 هوش مصنوعی": "https://news.google.com/rss/search?q=Artificial+Intelligence+OR+OpenAI+OR+ChatGPT&hl=en-US&gl=US&ceid=US:en",
    "💻 تکنولوژی و فناوری": "https://news.google.com/rss/search?q=technology+news&hl=en-US&gl=US&ceid=US:en",
    "🚀 فضا و کیهان‌شناسی": "https://news.google.com/rss/search?q=Space+exploration+OR+NASA+OR+SpaceX&hl=en-US&gl=US&ceid=US:en",
    "🔬 علوم و کشفیات": "https://news.google.com/rss/search?q=science+discovery+OR+biotech&hl=en-US&gl=US&ceid=US:en"
}

SEEN_LINKS = set()
MAX_MEMORY = 300

def clean_html(raw_html):
    """پاک‌سازی تگ‌های HTML"""
    if not raw_html:
        return ""
    return re.sub('<[^<]+?>', '', raw_html).strip()

def extract_image_from_google(entry):
    """استخراج تصویر مقاله در صورت وجود در RSS"""
    try:
        # بررسی وجود تصویر در summary
        summary = entry.get("summary", "")
        if "<img" in summary:
            soup = BeautifulSoup(summary, 'html.parser')
            img = soup.find('img')
            if img and img.get('src'):
                return img['src']
    except Exception:
        pass
    return None

def translate_to_persian(text):
    """ترجمه روان به فارسی"""
    if not text:
        return ""
    try:
        # ترجمه متن‌های کوتاه خلاصه خبر
        return GoogleTranslator(source='auto', target='fa').translate(text[:2000])
    except Exception as e:
        print(f"خطا در ترجمه: {e}")
        return text

def send_telegram_photo_or_msg(caption, photo_url=None):
    """ارسال خبر به همراه عکس (در صورت وجود) یا فقط متن"""
    if not TOKEN:
        print("خطا: BOT_TOKEN تنظیم نشده است!")
        return False

    # اگر عکس وجود داشت، عکس ارسال کن
    if photo_url:
        url = f"https://api.telegram.org/bot{TOKEN}/sendPhoto"
        payload = {
            "chat_id": CHAT_ID,
            "photo": photo_url,
            "caption": caption,
            "parse_mode": "HTML"
        }
    else:
        # در غیر این صورت پیام متنی ساده فرستاده شود
        url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
        payload = {
            "chat_id": CHAT_ID,
            "text": caption,
            "parse_mode": "HTML",
            "disable_web_page_preview": False
        }
    
    try:
        res = requests.post(url, data=payload, timeout=15)
        # اگر ارسال عکس شکست خورد، پیام متنی ارسال کن
        if photo_url and res.status_code != 200:
            return send_telegram_photo_or_msg(caption, photo_url=None)
        return res.status_code == 200
    except Exception as e:
        print(f"خطا در ارسال به تلگرام: {e}")
        return False

def fetch_feed_custom(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        response = requests.get(url, headers=headers, timeout=15)
        return feedparser.parse(response.content)
    except Exception as e:
        print(f"خطا در دریافت فید: {e}")
        return feedparser.parse(url)

def process_tech_feeds(item_count=2):
    print("🔍 در حال بررسی اخبار علمی و تکنولوژی...")

    for category_name, feed_url in TECH_FEEDS.items():
        try:
            feed = fetch_feed_custom(feed_url)

            if not feed.entries:
                continue

            # بررسی اخبار جدید
            for entry in reversed(feed.entries[:item_count]):
                link = entry.get("link", "")
                title_en = entry.get("title", "").strip()
                
                if not link or not title_en or link in SEEN_LINKS:
                    continue

                # استخراج خلاصه و عکس
                summary_raw = entry.get("summary", "") or entry.get("description", "")
                summary_en = clean_html(summary_raw)[:300]
                photo_url = extract_image_from_google(entry)

                # ترجمه عنوان و خلاصه
                title_fa = translate_to_persian(title_en)
                summary_fa = translate_to_persian(summary_en) if summary_en else ""

                # ساخت قالب شکیل برای اخبار علمی
                caption = f"<b>{category_name}</b>\n\n"
                caption += f"📌 <b>{title_fa}</b>\n\n"
                if summary_fa:
                    caption += f"📝 {summary_fa}...\n\n"
                
                caption += f"🔗 <a href='{link}'>مشاهده و مطالعه کامل خبر</a>"

                # ارسال به تلگرام
                if send_telegram_photo_or_msg(caption, photo_url):
                    print(f"✅ خبر ارسال شد: {title_en[:30]}")
                    SEEN_LINKS.add(link)
                    if len(SEEN_LINKS) > MAX_MEMORY:
                        SEEN_LINKS.pop()
                    time.sleep(3) # فاصله بین ارسال پیام‌ها

        except Exception as e:
            print(f"خطا در پردازش دسته {category_name}: {e}")

def news_loop():
    # بار اول ۳ خبر اول هر دسته را می‌گیرد
    process_tech_feeds(item_count=2)
    while True:
        # هر ۲۰ دقیقه اخبار جدید بررسی می‌شود
        time.sleep(1200)
        try:
            process_tech_feeds(item_count=1)
        except Exception as e:
            print(f"خطا در حلقه اصلی: {e}")

if __name__ == "__main__":
    t = threading.Thread(target=run_flask)
    t.daemon = True
    t.start()
    news_loop()
