# 🤖 ZIYRAK — O'zbek tilidagi Ovozli Sun'iy Intellekt Yordamchisi

**Ziyrak** — O'zbek tili uchun maxsus ishlab chiqilgan, ilg'or sun'iy intellekt modellariga (Claude 3.5 Sonnet) va eng yangi bepul Neural TTS texnologiyalariga asoslangan to'laqonli ovozli shaxsiy virtual yordamchi. U sizning ovozli va yozma buyruqlaringizni tahlil qiladi va tizim amallarini tezkorlik bilan bajaradi.

---

## ✨ Asosiy Imkoniyatlar

- 🎙️ **Tezkor Ovozli Muloqot:** O'zbek tili uchun eng ravon va tabiiy gapiradigan bepul Neural TTS texnologiyasi (`uz-UZ-Madina` va `uz-UZ-Sardor` ovozlari).
- 💬 **Telegram Integratsiyasi:** Telegram orqali kontaktlaringizga matnli xabarlarni ovozli buyruq yordamida to'g'ridan-to'g'ri yuborish.
- 🌦️ **Ob-havo va Kurslar:** Markaziy Bankning rasmiy valyuta kurslari hamda dunyo shaharlari ob-havosini real vaqtda ko'rish va ovozli eshitish.
- 💻 **Kompyuterni Boshqarish:** Ilovalarni ochish, terminal buyruqlarini bajarish, fayllarni yaratish, o'chirish va saralash.
- 🔍 **Aqlli Internet Qidiruv:** DuckDuckGo va AI yordamida eng so'nggi xabarlar hamda faktlarni tezkor izlab, o'zbek tilida tahlil qilish.
- ⏰ **Budilnik va Eslatmalar:** Kelajakdagi muhim amallar uchun vaqtli eslatma va ovozli budilniklar o'rnatish.
- 🎨 **Siri-Style UI:** Siri to'lqinlari bilan boyitilgan, zamonaviy va chiroyli Glassmorphism visual dizayn hamda bir nechta mavzular.

---

## 🛠️ O'rnatish va Sozlash

### 1. Loyihani yuklab olish (Clone)
```bash
git clone https://github.com/Abdurashid001/ZIYRAK.git
cd ZIYRAK
```

### 2. Virtual Muhitni yaratish va faollashtirish
```bash
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# yoki Windows uchun:
# venv\Scripts\activate
```

### 3. Kutubxonalarni o'rnatish
```bash
pip install -r requirements.txt
# yoki quyidagi kerakli kutubxonalarni o'rnating:
pip install fastapi uvicorn httpx anthropic pydantic python-dotenv edge-tts telethon
```

### 4. `.env` faylini sozlash
Loyiha papkasida `.env` nomli fayl yarating va quyidagi kalitlarni kiriting:
```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Telegram API sozlamalari (xabar yuborish uchun)
TELEGRAM_API_ID=your_api_id
TELEGRAM_API_HASH=your_api_hash
TELEGRAM_PHONE=your_phone_number_with_country_code # Masalan: +998901234567

# Azure TTS (Ixtiyoriy - bo'lmasa bepul Edge-TTS ishlaydi)
AZURE_SPEECH_KEY=
AZURE_SPEECH_REGION=eastus
```

---

## 🚀 Ishga tushirish

### 1. Telegram sessiyasini yaratish (Faqat birinchi marta)
Telegram xabarlarini yuborish uchun quyidagi scriptni ishga tushiring va kelgan kodni kiriting:
```bash
python3 login_telegram.py
```
Bu tizimda xavfsiz `ziyrak_session.session` faylini yaratadi.

### 2. Backend serverni yoqish
```bash
python3 main.py
```
Server ishga tushgach, brauzerda **`http://127.0.0.1:8000`** manziliga kiring.

---

## 🌐 Ngrok yordamida Telefonda ishlatish
Ziyrakni smartfoningizda ochib, mikrofon orqali gaplashish uchun ngrok orqali HTTPS yo'lagini oching:

1. Serveringiz 8000-portda ishlab tursin.
2. Yangi terminalda quyidagi buyruqni bosing:
   ```bash
   ngrok http 8000
   ```
3. Terminalda hosil bo'lgan `https://xxx.ngrok-free.app` havolasini telefoningiz brauzerida oching va Ziyrakdan zavqlaning!

---

## ℹ️ Loyiha Haqida
- 👤 **Asoschisi:** Abdurashid
- 📅 **Yaratilgan vaqti:** May, 2026-yil
- 🛡️ **Litsenziya:** MIT License
