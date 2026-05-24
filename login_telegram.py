import os
import asyncio
from telethon import TelegramClient
from dotenv import load_dotenv

load_dotenv()

API_ID = int(os.getenv("TELEGRAM_API_ID", 0))
API_HASH = os.getenv("TELEGRAM_API_HASH", "")
PHONE = os.getenv("TELEGRAM_PHONE", "")

async def main():
    if not API_ID or not API_HASH or not PHONE:
        print("❌ Xatolik: .env faylida TELEGRAM_API_ID, TELEGRAM_API_HASH yoki TELEGRAM_PHONE yetishmayapti!")
        return

    print("🤖 Ziyrak Telegram sessiyasini faollashtirish...")
    print(f"Telefon raqam: {PHONE}")
    
    # Initialize the client
    client = TelegramClient('ziyrak_session', API_ID, API_HASH)
    
    await client.start(phone=PHONE)
    
    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"✅ Muvaffaqiyatli ulandi! Siz: {me.first_name} ({me.username or 'username yoq'}) bo'lib kirdingiz.")
        print("Sessiya 'ziyrak_session.session' faylida saqlandi. Endi Ziyrak orqali kontaktlaringizga to'g'ridan-to'g'ri xabar yuborishingiz mumkin!")
    else:
        print("❌ Ulanish amalga oshmadi.")
        
    await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
