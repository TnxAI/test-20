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
FILE_URL = "https://cdn.maktabkhooneh.org/videos/hq42186033708604331771140291.mp4?expire=1798376184&token=06d1ca014b835a46e6c6d19638a4c39e&md5=BtHKAUuDWkbmxtGWOKTDng=="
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

    max_retries = 3
    for attempt in range(max_retries):
        try:
            print(f"Uploading to Telegram (attempt {attempt + 1}/{max_retries})...")
            uploaded_file = await asyncio.wait_for(
                client.upload_file(
                    file_path,
                    part_size_kb=256,
                    timeout=120,
                ),
                timeout=600,  # 10 minutes per attempt
            )
            await client.send_file(
                target,
                file=uploaded_file,
                force_document=True,
            )
            print("Upload complete!")
            return
        except (FloodWaitError, FloodError) as e:
            wait_time = getattr(e, "seconds", 5)
            print(f"Rate limited, waiting {wait_time} seconds before retry...")
            await asyncio.sleep(wait_time)
        except (asyncio.TimeoutError, ConnectionError) as e:
            print(f"Attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                await asyncio.sleep(5 * (attempt + 1))
            else:
                raise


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
