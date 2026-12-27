import asyncio
import os
import requests
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError, FloodError

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]

# تنظیم دستی لینک فایل و آیدی/یوزرنیم کانال
FILE_URL = "https://hajifirouz40.cdn.asset.aparat.com/aparat-video/1d79cff66cd57d2aaa5da1611b0f3b2675012654-720p.mp4?wmsAuthSign=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbiI6IjJlZTgyMDYxOGIwNjJlYzBiYjI1ZmUxMDg1N2ZhZjk2IiwiZXhwIjoxNzk4Mzg5MTAwLCJpc3MiOiJTYWJhIElkZWEgR1NJRyJ9.twN208A-ty6aPhAXq_gsRKOtOD0QjGryQqInMIwGHgw"
TARGET_CHANNEL = "MaktabKhoonehDB"  # یا آیدی عددی مثل -1001234567890

LOCAL_FILENAME = "downloaded_file.mp4"
TEMP_FILENAME = "downloaded_file.mp4.part"


def download_file(url: str, final_path: str, temp_path: str) -> str:
    print(f"Starting download: {url}")
    with requests.get(url, stream=True, timeout=(15, 120)) as response:
        response.raise_for_status()
        total_size = int(response.headers.get("content-length", 0))
        downloaded = 0

        try:
            with open(temp_path, "wb") as f:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total_size > 0:
                            percent = downloaded / total_size * 100
                            print(
                                f"\rDownload progress: {percent:.1f}% "
                                f"({downloaded/1024/1024:.1f} MB / {total_size/1024/1024:.1f} MB)",
                                end="",
                            )
            os.replace(temp_path, final_path)
        except Exception:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise

    print("\nDownload complete")
    return final_path


def choose_part_size_kb(file_size: int) -> int:
    mb = file_size / (1024 * 1024)
    if mb < 100:
        return 128
    if mb < 500:
        return 256
    return 512


async def upload_with_retry(file_path: str, target) -> None:
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size / 1024 / 1024:.1f} MB")

    max_attempts = 3
    part_size_kb = choose_part_size_kb(file_size)
    stall_timeout = 180 + file_size / (32 * 1024)

    for attempt in range(1, max_attempts + 1):
        client = None
        try:
            print(f"Attempt {attempt}/{max_attempts}: connecting...")
            client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
            await client.connect()

            if not await client.is_user_authorized():
                raise RuntimeError("SESSION_STRING is not authorized")

            entity = await client.get_entity(target)

            print("Uploading...")
            uploaded_file = await asyncio.wait_for(
                client.upload_file(file_path, part_size_kb=part_size_kb),
                timeout=stall_timeout,
            )
            await client.send_file(entity, file=uploaded_file, force_document=True)
            print("Upload complete!")
            return

        except FloodWaitError as e:
            wait_time = int(getattr(e, "seconds", 10)) + 2
            print(f"FloodWaitError: sleeping {wait_time}s...")
            await asyncio.sleep(wait_time)
        except FloodError as e:
            print(f"FloodError: {e}")
            if attempt == max_attempts:
                raise
            await asyncio.sleep(15)
        except (asyncio.TimeoutError, ConnectionError, OSError) as e:
            print(f"Attempt {attempt} failed: {type(e).__name__}: {e}")
            if attempt == max_attempts:
                raise
            await asyncio.sleep(3 * attempt)
        finally:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception:
                    pass


def main() -> None:
    if not os.path.exists(LOCAL_FILENAME):
        download_file(FILE_URL, LOCAL_FILENAME, TEMP_FILENAME)

    try:
        asyncio.run(upload_with_retry(LOCAL_FILENAME, TARGET_CHANNEL))
    finally:
        if os.environ.get("CLEANUP_AFTER_UPLOAD", "1") == "1" and os.path.exists(LOCAL_FILENAME):
            os.remove(LOCAL_FILENAME)


if __name__ == "__main__":
    main()
