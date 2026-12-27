import asyncio
import os
import requests
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError, FloodError

# ========== 1. CONFIGURATION ==========
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]

# ========== EDIT THESE TWO LINES ==========
FILE_URL = "https://cdn.maktabkhooneh.org/videos/hq49184810219622351771139171.mp4?expire=1798371360&token=7c4042077c4e1a8ace918efe05fbeb31&md5=fEBCB3xOGorOkY7-BfvrMQ=="
TARGET_CHANNEL = "MaktabKhoonehDB"
# ==========================================

LOCAL_FILENAME = "downloaded_file.mp4"


# ========== 2. DOWNLOAD FILE ==========
def download_file(url: str, filename: str) -> str:
    print(f"Starting download: {url}")
    response = requests.get(url, stream=True, timeout=60)
    response.raise_for_status()

    total_size = int(response.headers.get("content-length", 0))
    downloaded = 0

    with open(filename, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):
            if chunk:
                f.write(chunk)
                downloaded += len(chunk)
                if total_size > 0:
                    percent = downloaded / total_size * 100
                    print(
                        f"\rDownload progress: {percent:.1f}% "
                        f"({downloaded / 1024 / 1024:.1f} MB / "
                        f"{total_size / 1024 / 1024:.1f} MB)",
                        end="",
                    )
    print("\nDownload complete")
    return filename


# ========== 3. UPLOAD TO TELEGRAM ==========
async def upload_to_telegram(client: TelegramClient, file_path: str, target: str) -> None:
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size / 1024 / 1024:.1f} MB")

    while True:
        try:
            print("Uploading to Telegram...")
            uploaded_file = await client.upload_file(
                file_path,
                part_size_kb=512,
            )
            break
        except (FloodWaitError, FloodError) as e:
            wait_time = getattr(e, "seconds", 3)
            print(f"Rate limited, waiting {wait_time} seconds before retry...")
            await asyncio.sleep(wait_time)

    await client.send_file(
        target,
        file=uploaded_file,
        force_document=True,
    )
    print("Upload complete!")


# ========== 4. MAIN ==========
async def main() -> None:
    if not os.path.exists(LOCAL_FILENAME):
        download_file(FILE_URL, LOCAL_FILENAME)
    else:
        print(f"Local file already exists, skipping download: {LOCAL_FILENAME}")

    client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
    await client.connect()

    try:
        await upload_to_telegram(client, LOCAL_FILENAME, TARGET_CHANNEL)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
