import asyncio
import os

# Import the async send_telegram function from the main FastAPI app
# Ensure that the file paths are correct – main.py resides in the same directory
from main import send_telegram_message as send_telegram

async def main():
    """Simple test harness for the Telegram send_telegram tool.
    
    It reads optional environment variables so you can customise the
    target contact and the message without editing the script.
    """
    # You can set these in your .env for a quick test, e.g.:
    #   TEST_TELEGRAM_CONTACT=example_user
    #   TEST_TELEGRAM_MESSAGE="Salom, bu test xabari!"
    name_or_username = os.getenv("TEST_TELEGRAM_CONTACT", "self")
    text = os.getenv(
        "TEST_TELEGRAM_MESSAGE",
        "Salom! Bu Ziyrak Telegram test xabari."
    )

    # Call the async utility defined in main.py
    result = await send_telegram(name_or_username, text)
    print(result)

if __name__ == "__main__":
    # Run the async test harness
    asyncio.run(main())
