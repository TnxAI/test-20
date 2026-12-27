import asyncio
import os
import time
import requests
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import SessionPasswordNeededError

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
BOT_TOKEN = os.environ["BOT_TOKEN"]
PHONE = os.environ["PHONE_NUMBER"]  # مثال: +989123456789
ALLOWED_USER_ID = os.environ.get("ALLOWED_USER_ID")  # اختیاری؛ اگر خالی باشد هر اکانتی قبول می‌شود


def wait_for_code_from_bot(timeout_sec: int = 180) -> str:
    base_url = f"https://api.telegram.org/bot{BOT_TOKEN}"
    # تخلیه آپدیت‌های قدیمی
    resp = requests.get(f"{base_url}/getUpdates", timeout=30).json()
    offset = 0
    if resp.get("ok") and resp.get("result"):
        offset = resp["result"][-1]["update_id"] + 1

    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        r = requests.get(
            f"{base_url}/getUpdates",
            params={"offset": offset, "timeout": 20},
            timeout=30,
        ).json()
        if not r.get("ok"):
            time.sleep(2)
            continue

        for upd in r.get("result", []):
            offset = upd["update_id"] + 1
            msg = upd.get("message") or upd.get("edited_message")
            if not msg or "text" not in msg:
                continue

            sender_id = str(msg.get("from", {}).get("id", ""))
            if ALLOWED_USER_ID and sender_id != str(ALLOWED_USER_ID):
                continue

            text = msg["text"].strip()
            if text.isdigit():
                return text
    raise TimeoutError("کد ورود در مهلت مقرر از ربات دریافت نشد.")


async def main() -> None:
    client = TelegramClient(StringSession(), API_ID, API_HASH)
    await client.connect()

    sent = await client.send_code_request(PHONE)
    print("کد ارسال شد. کد را برای ربات بفرستید...")

    code = wait_for_code_from_bot()
    try:
        await client.sign_in(phone=PHONE, code=code, phone_code_hash=sent.phone_code_hash)
    except SessionPasswordNeededError:
        password = os.environ.get("TWO_FA_PASSWORD")
        if not password:
            raise RuntimeError("حساب رمز دومرحله‌ای دارد؛ TWO_FA_PASSWORD را تنظیم کنید.")
        await client.sign_in(password=password)

    session_str = client.session.save()
    print("SESSION_STRING (در Secrets ذخیره کنید):")
    print(session_str)
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
