import asyncio
import os
import sys
import requests
from telethon import TelegramClient
from telethon.tl.types import InputMediaDocument
from telethon.errors import FloodWaitError, FloodError

# ========== 1. CONFIGURATION ==========
# Read secrets from environment variables (recommended for GitHub).
# You can also hardcode them locally, but NEVER commit real credentials.
API_ID = int(os.environ.get("TG_API_ID", "12345678"))
API_HASH = os.environ.get("TG_API_HASH", "your_api_hash_here")
PHONE = os.environ.get("TG_PHONE", "+8613800000000")
SESSION_NAME = os.environ.get("TG_SESSION_NAME", "my_upload_session")

# The file URL to download and upload.
# You can edit this line directly, or set the FILE_URL environment variable.
FILE_URL = os.environ.get("FILE_URL", "https://example.com/your-1gb-file.mp4")

# Target channel username (without @) or a numeric chat_id.
# Example: "my_channel" or "-1001234567890"
TARGET_CHANNEL = os.environ.get("TG_TARGET_CHANNEL", "my_channel")

# Local filename used for the downloaded file.
LOCAL_FILENAME = os.environ.get("LOCAL_FILENAME", "downloaded_file.mp4")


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
