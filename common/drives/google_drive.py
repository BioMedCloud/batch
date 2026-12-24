import io
import json
import os
import re
from pathlib import Path

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaIoBaseDownload


def extract_file_id(url: str) -> str:
    """
    Extracts the file ID from a Google Drive file URL.
    """
    # Use a regular expression to search for the file ID pattern
    match = re.search(r'/d/([^/]+)/', url)
    if match:
        return match.group(1)
    else:
        raise ValueError("Invalid Google Drive URL")


def download_file_google_drive(url: str, target_file_path: Path):
    """
    See official doc: https://developers.google.com/drive/api/guides/manage-downloads
    """
    secret = json.loads(os.environ["SECRET"])

    # Retrieve service account info
    GOOGLE_DRIVE_SERVICE_ACCOUNT_INFO = secret["google_drive_service_account_info"]

    # Create credentials for Google Drive API
    credentials = service_account.Credentials.from_service_account_info(
        GOOGLE_DRIVE_SERVICE_ACCOUNT_INFO,
        scopes=['https://www.googleapis.com/auth/drive.readonly']
    )

    # Create drive api client
    service = build('drive', 'v3', credentials=credentials)

    try:
        file_id = extract_file_id(url)
        request = service.files().get_media(fileId=file_id)
        file = io.BytesIO()
        downloader = MediaIoBaseDownload(file, request)
        done = False
        while done is False:
            status, done = downloader.next_chunk()

        # Move the cursor to the beginning of the buffer
        file.seek(0)

        # Write the file to target_file_path
        with target_file_path.open("wb") as f:
            f.write(file.getvalue())
    except HttpError as error:
        # `from None` hides the original error, whose message contains the file ID.
        raise Exception(f"Failed to download the file from Google Drive: HTTP {error.resp.status}. "
                        "Check that anyone with the link can view the file.") from None

    print("Google Drive file downloaded")
