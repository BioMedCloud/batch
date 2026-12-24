from pathlib import Path

import requests


def download_file_dropbox(url: str, target_file_path: Path):
    # Convert the Dropbox shared URL into a direct download link for the zip file
    download_url = url.replace("dl=0", "raw=1")

    try:
        # Send a request to download the file in chunks
        response = requests.get(download_url, stream=True, timeout=60)
        response.raise_for_status()

        # Save the downloaded content to the target file path
        with target_file_path.open("wb") as file:
            # Use an 8KB chunk size to balance memory usage (lower with smaller chunks) and download speed (higher with larger chunks).
            for chunk in response.iter_content(chunk_size=8 * 1024):
                file.write(chunk)
    except requests.HTTPError as error:
        # `from None` hides the original error, whose message contains the URL.
        raise Exception(f"Failed to download the file from Dropbox: HTTP {error.response.status_code}") from None
    except requests.RequestException as error:
        raise Exception(f"Failed to download the file from Dropbox: {type(error).__name__}") from None

    print("Dropbox file downloaded")
