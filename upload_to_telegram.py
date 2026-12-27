import asyncio
import os
import requests
from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import FloodWaitError, FloodError

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
SESSION_STRING = os.environ["SESSION_STRING"]

FILE_URL = "https://hajifirouz40.cdn.asset.aparat.com/aparat-video/1d79cff66cd57d2aaa5da1611b0f3b2675012654-720p.mp4?wmsAuthSign=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbiI6IjJlZTgyMDYxOGIwNjJlYzBiYjI1ZmUxMDg1N2ZhZjk2IiwiZXhwIjoxNzk4Mzg5MTAwLCJpc3MiOiJTYWJhIElkZWEgR1NJRyJ9.twN208A-ty6aPhAXq_gsRKOtOD0QjGryQqInMIwGHgw"
TARGET_CHANNEL = "MaktabKhoonehDB"
LOCAL_FILENAME = "downloaded_file.mp4"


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
                    print(f"\rDownload progress: {percent:.1f}% ({downloaded/1024/1024:.1f} MB / {total_size/1024/1024:.1f} MB)", end="")
    print("\nDownload complete")
    return filename


async def upload_with_retry(file_path: str, target: str) -> None:
    """每次重试都创建全新连接，避免复用卡在重连循环中的旧连接"""
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size / 1024 / 1024:.1f} MB")

    max_attempts = 3
    # 每次尝试的卡死超时：90秒 + 文件大小/64KB每秒
    stall_timeout = 90 + file_size / (64 * 1024)

    for attempt in range(1, max_attempts + 1):
        client = None
        try:
            print(f"Attempt {attempt}/{max_attempts}: connecting...")
            client = TelegramClient(StringSession(SESSION_STRING), API_ID, API_HASH)
            await client.connect()

            print("Uploading...")
            uploaded_file = await asyncio.wait_for(
                client.upload_file(file_path, part_size_kb=128),
                timeout=stall_timeout,
            )
            await client.send_file(target, file=uploaded_file, force_document=True)
            print("Upload complete!")
            return

        except (FloodWaitError, FloodError) as e:
            wait_time = getattr(e, "seconds", 5)
            print(f"Flood wait {wait_time}s...")
            await asyncio.sleep(wait_time)
        except (asyncio.TimeoutError, ConnectionError) as e:
            print(f"Attempt {attempt} failed: {type(e).__name__}: {e}")
            if attempt < max_attempts:
                await asyncio.sleep(2 if attempt == 1 else 5)
            else:
                raise
        finally:
            if client is not None:
                try:
                    await client.disconnect()
                except Exception:
                    pass


async def main() -> None:
    if not os.path.exists(LOCAL_FILENAME):
        download_file(FILE_URL, LOCAL_FILENAME)
    await upload_with_retry(LOCAL_FILENAME, TARGET_CHANNEL)


if __name__ == "__main__":
    asyncio.run(main())
