#!/usr/bin/env python3
import argparse
import json
import os

import boto3

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "progress", type=int, help="Percentage of completion"
    )
    args = parser.parse_args()

    is_local_run = os.getenv("IS_LOCAL_RUN", 'false').lower() == 'true'
    if not is_local_run:
        s3_client = boto3.client('s3')
        payload = json.loads(os.environ["PAYLOAD"])
        response = s3_client.put_object(
            Body=str(args.progress),
            Bucket=payload["bucket"],
            Key=payload["output_folder"]+"progress",
        )

    print(f"Reported progress: {str(args.progress)}%")
