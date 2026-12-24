from pathlib import Path
from urllib.parse import urlparse

import boto3


def download_file_from_s3(s3_uri: str, target_file_path: Path) -> None:
    """
    Format of S3 URI: 's3://[bucket]/[key]', where 'key' is a path possibly containing '/'s.
    """
    print("Trying to download a file from S3.")
    parsed = urlparse(s3_uri)

    if parsed.scheme != "s3":
        raise ValueError("Not an S3 URI")

    bucket = parsed.netloc
    key = parsed.path.lstrip("/")

    if not bucket or not key:
        raise ValueError("Invalid S3 URI format")

    s3_client = boto3.client("s3")
    s3_client.download_file(bucket, key, str(target_file_path))
