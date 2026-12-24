#!/usr/bin/env python3

import json
import logging
import os
import subprocess
from pathlib import Path

from app.drives.drive import download_file
from app.utils import create_zip, extract_zip, upload_file
from pydantic import HttpUrl

# The default level is WARNING, so we need to set it lower to include INFO.
logging.basicConfig(level=logging.INFO)
# httpx logs the full URL of each request at INFO level, and a URL can give access to a user's file.
logging.getLogger("httpx").setLevel(logging.WARNING)

is_local_run = os.getenv("IS_LOCAL_RUN", 'false').lower() == 'true'
payload = json.loads(os.environ["PAYLOAD"])

TMP_DIR_PATH = Path.cwd() / 'temp'
INPUT_FILE_PATH = TMP_DIR_PATH / 'input.zip'
INPUT_DIR_PATH = Path.cwd() / 'input'
OUTPUT_DIR_PATH = Path.cwd() / 'output'

# Create parent directories beforehand because functions like shutil.copy require this.
os.makedirs(TMP_DIR_PATH, exist_ok=True)
os.makedirs(INPUT_DIR_PATH, exist_ok=True)
os.makedirs(OUTPUT_DIR_PATH, exist_ok=True)

input_file_url = payload.get("input_file_url")
if input_file_url:
    # Download the input file.
    download_file(input_file_url, INPUT_FILE_PATH)
    print("Input file downloaded")

    # Unzip the input file.
    extract_zip(INPUT_FILE_PATH, INPUT_DIR_PATH)
    print("Input file unzipped")
elif not is_local_run:
    raise Exception("Missing input file url!")

# Run the app, where the app can be any executable, not limited to Python scripts.
# Note that subprocess.run requires all the args be strings.
# If `capture_output` is true, stdout and stderr will be captured.
result = subprocess.run(["/app/algorithm/run.py",
                         "--config", json.dumps(payload["config"]),
                         "--input-dir-path", INPUT_DIR_PATH,
                         "--output-dir-path", OUTPUT_DIR_PATH],
                        capture_output=False, text=True)

# Print the results.
print("Return code:", result.returncode)

# Zip the output directory.
OUTPUT_ZIP_PATH = TMP_DIR_PATH / 'output.zip'
create_zip(OUTPUT_DIR_PATH, OUTPUT_ZIP_PATH)

if not is_local_run:
    # Assume there are "preview_image.tiff" and "coordinates.csv".
    # Upload files to S3 bucket.
    upload_file(OUTPUT_DIR_PATH / "preview_image.tiff", payload["bucket"],
                payload["output_folder"] + "preview_image.tiff")
    upload_file(OUTPUT_DIR_PATH / "coordinates.csv", payload["bucket"],
                payload["output_folder"] + "coordinates.csv")
    upload_file(OUTPUT_ZIP_PATH, payload["bucket"],
                payload["output_folder"] + "output.zip")
