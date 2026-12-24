from pathlib import Path
from zipfile import is_zipfile

from pydantic import HttpUrl, ValidationError

from app.drives.dropbox import download_file_dropbox
from app.drives.google_drive import download_file_google_drive
from app.drives.onedrive import OneDriveFileDownloader
from app.drives.s3 import download_file_from_s3


def download_file_from_http_url(url: HttpUrl, target_file_path: Path) -> None:
    if url.host == "1drv.ms":
        o = OneDriveFileDownloader(str(url))
        o.download(target_file_path)
    elif url.host == "drive.google.com":
        download_file_google_drive(str(url), target_file_path)
    elif url.host == "www.dropbox.com":
        download_file_dropbox(str(url), target_file_path)
    else:
        raise Exception("Unknown drive")


def download_file(url: str, target_file_path: Path) -> None:
    """
    Here, 'url' means either S3 URI or HTTP URL,
    even though, to be accurate, an S3 URI is not really a URL.

    Don't print the URL or put it in an error message, because a shared link gives access to the file.
    """
    print("Trying to download the input file")

    if url.startswith("s3://"):
        # It's an S3 URI.
        download_file_from_s3(url, target_file_path)
    elif url.startswith(("http://", "https://")):
        # It's an HTTP/HTTPS URL.
        try:
            download_file_from_http_url(HttpUrl(url), target_file_path)
        except ValidationError:
            # `from None` hides the original error, whose message contains the URL.
            raise Exception("Invalid HTTP URL of the input file") from None
    else:
        raise Exception("Unknown URL format of the input file")

    # For example, a drive returns a web page instead of the file if the link is not public.
    if not is_zipfile(target_file_path):
        raise Exception("The downloaded input file is not a ZIP file. "
                        "Check that the link points to a ZIP file and that anyone with the link can view it.")
