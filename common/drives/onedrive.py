import asyncio
from base64 import b64encode
from pathlib import Path

import httpx


def encode_sharing_url(sharing_url: str) -> str:
    """
    According to OneDrive docs, we first need to "transform the URL into a sharing token."
    See https://learn.microsoft.com/en-us/onedrive/developer/rest-api/api/shares_get?view=odsp-graph-online#encoding-sharing-urls.
    """
    # Note that `b64encode` handles bytes, not a string, so we need the extra `encode` and `decode` steps.
    base64_value = b64encode(sharing_url.encode()).decode()
    encoded_url = "u!" + base64_value.rstrip('=').replace('/', '_').replace('+', '-')
    return encoded_url


class OneDriveFileDownloader:
    def __init__(self, url: str) -> None:
        self._url = url
        self._api = "https://api.onedrive.com/v1.0/shares/"
        # Async is needed when we need concurrency (downloading multiple files concurrently).
        self._client = httpx.AsyncClient()

    async def _get_download_url(self, url: str) -> str:
        # Consider only single file, for now.
        request_url = self._api + encode_sharing_url(url) + "/driveItem"
        response = await self._client.get(request_url)
        response.raise_for_status()
        # Don't print the response, because it contains a temporary download URL.
        download_url = response.json().get("@content.downloadUrl")
        if not download_url:
            raise Exception("OneDrive didn't return a download URL. Check that the link points to a single file.")
        return download_url

    async def _download(self, download_url: str, target_file_path: Path) -> None:
        with target_file_path.open("wb") as f:
            async with self._client.stream("GET", download_url) as response:
                response.raise_for_status()
                async for chunk in response.aiter_bytes():
                    f.write(chunk)

    def download(self, target_file_path: Path) -> None:
        async def _runner() -> None:
            download_url = await self._get_download_url(self._url)
            await self._download(download_url, target_file_path)
            await self._client.aclose()

        try:
            asyncio.run(_runner())
        except httpx.HTTPStatusError as error:
            # `from None` hides the original error, whose message contains the URL.
            raise Exception(f"Failed to download the file from OneDrive: HTTP {error.response.status_code}") from None
        except httpx.RequestError as error:
            raise Exception(f"Failed to download the file from OneDrive: {type(error).__name__}") from None
        print("OneDrive file downloaded")
