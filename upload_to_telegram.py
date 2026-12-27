import asyncio
import os
import requests
from telethon import TelegramClient
from telethon.tl.types import InputMediaDocument
from telethon.errors import FloodWaitError, FloodError

# ========== 1. CONFIGURATION ==========
# Secrets come from GitHub Actions Secrets (exact names: API_ID, API_HASH, PHONE)
API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
PHONE = os.environ["PHONE"]

# Session file name (saved in the runner workspace, not committed)
SESSION_NAME = "my_upload_session"

# ========== EDIT THESE TWO LINES ==========
# Put your file URL here directly.
FILE_URL = "https://hajifirouz38.cdn.asset.aparat.com/aparat-video/9c4ac470ca2beb4b5bf114a328a46e5067813880-360p.mp4?wmsAuthSign=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbiI6IjYxY2I2NzA1NmQ2ZjcwMDFkNTQyMGFjYTkwMjE3YWVjIiwiZXhwIjoxNzk4MzgzNDI5LCJpc3MiOiJTYWJhIElkZWEgR1NJRyJ9.82Kvnn_KNME3LcZdx7Y-GkP_65s3Ron3R8w4RYBEx20"

# Target channel username (without @) or numeric chat_id.
# Example: "my_channel" or "-1001234567890"
TARGET_CHANNEL = "MaktabKhoonehDB"
# ==========================================

# Local filename used for the downloaded file.
LOCAL_FILENAME = "downloaded_file.mp4"


# ========== 2. DOWNLOAD FILE ==========
def download_file(url: str, filename: str) -> str:
    """Download a file from a URL to a local path with progress output."""
    print(f"Starting download: {url}")
    response = requests.get(url, stream=True, timeout=60)
    response.raise_for_status()

    total_size = int(response.headers.get("content-length", 0))
    downloaded = 0

    with open(filename, "wb") as f:
        for chunk in response.iter_content(chunk_size=1024 * 1024):  # 1 MB chunks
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
    """Upload a local file to a Telegram channel using the large-file API."""
    file_size = os.path.getsize(file_path)
    print(f"File size: {file_size / 1024 / 1024:.1f} MB")

    # Important: call upload_file() manually to enable the large-file upload API.
    # part_size_kb=512*1024 (512 MB) is the maximum supported chunk size.
    while True:
        try:
            print("Uploading to Telegram...")
            uploaded_file = await client.upload_file(
                file_path,
                part_size_kb=512 * 1024,
            )
            break
        except (FloodWaitError, FloodError) as e:
            # Non-Premium accounts may hit rate limits when uploading large files.
            wait_time = getattr(e, "seconds", 3)
            print(f"Rate limited, waiting {wait_time} seconds before retry...")
            await asyncio.sleep(wait_time)

    # Wrap the uploaded file in InputMediaDocument to force document mode.
    await client.send_file(
        target,
        file=InputMediaDocument(uploaded_file),
        force_document=True,
    )
    print("Upload complete!")


# ========== 4. MAIN ==========
async def main() -> None:
    # Download the file if it does not already exist locally.
    if not os.path.exists(LOCAL_FILENAME):
        download_file(FILE_URL, LOCAL_FILENAME)
    else:
        print(f"Local file already exists, skipping download: {LOCAL_FILENAME}")

    # Connect to Telegram and upload.
    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.start(phone=PHONE)

    try:
        await upload_to_telegram(client, LOCAL_FILENAME, TARGET_CHANNEL)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
