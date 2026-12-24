import logging
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import boto3
from botocore.exceptions import ClientError


def upload_file(file_name, bucket, object_name=None):
    """Upload a file to an S3 bucket.
    This is a snippet taken from https://boto3.amazonaws.com/v1/documentation/api/latest/guide/s3-uploading-files.html#uploading-files.
    Note that boto3 can find AWS credentials automatically, so we don't need to specify the credentials manually.
    On developer's computer, "shared credential file" in `~/.aws/credentials` can be used;
    in AWS ECR container, credentials will also be handled automatically.

    :param file_name: File to upload
    :param bucket: Bucket to upload to
    :param object_name: S3 object name. If not specified then file_name is used
    :return: True if file was uploaded, else False
    """

    # If S3 object_name was not specified, use file_name.
    if object_name is None:
        object_name = os.path.basename(file_name)

    # Upload the file.
    s3_client = boto3.client('s3')
    try:
        # The response is None.
        response = s3_client.upload_file(file_name, bucket, object_name)
    except ClientError as e:
        logging.error(e)
        return False
    logging.info(f"File {file_name} uploaded to S3 bucket {bucket}")
    return True


def extract_zip(zip_file_path: Path, target_dir_path: Path):
    """
    Extracts the contents of a ZIP file to the target directory.
    """
    # Load the ZIP file.
    with ZipFile(zip_file_path, 'r') as zf:
        # Extract all the contents.
        zf.extractall(path=target_dir_path)


def create_zip(source_dir_path: Path, zip_file_path: Path):
    """
    Creates a ZIP file from the contents of a directory.
    Note that in the zip file there won't be an extra layer of folder:
    e.g. if source_dir_path is foo/bar/,
    then the zip file won't have a top-level folder named "bar" inside.
    Note that zip_file_path shouldn't be in source_dir_path since that
    would cause a recursion problem.
    """
    # Using ZipFile provides more advanced control than shutil.make_archive().
    # Use ZIP_DEFLATED for compression, instead of the default ZIP_STORED.
    with ZipFile(zip_file_path, 'w', ZIP_DEFLATED) as zf:
        # Walk through the directory.
        for root, _dirs, files in os.walk(source_dir_path):
            for file in files:
                # Get the full file path.
                file_path = os.path.join(root, file)
                # Calculate the archive name.
                arcname = os.path.relpath(file_path, source_dir_path)
                # Add file to zip.
                zf.write(file_path, arcname=arcname)
