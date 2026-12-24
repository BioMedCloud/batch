#!/usr/bin/env python3
import argparse
import json
import subprocess
import time
from pathlib import Path
from shutil import copy


def main():
    # There's no need for allowing abbreviation, for now.
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument(
        "--config", type=str, required=True, help="Configuration in JSON"
    )
    parser.add_argument(
        "--input-dir-path", type=str, required=True, help="Input directory path"
    )
    parser.add_argument(
        "--output-dir-path", type=str, required=True, help="Output directory path"
    )
    args = parser.parse_args()

    # Run actual computation.
    print(f"Running computation for config: \n{json.loads(args.config)}", flush=True)
    print(f"Input directory path is: {args.input_dir_path}", flush=True)
    print(f"Output directory path is: {args.output_dir_path}", flush=True)
    print(f"This is a mock algorithm.", flush=True)

    for progress in range(10, 100+1, 10):
        time.sleep(1)
        subprocess.run(["/app/report_progress.py", str(progress)],
                       capture_output=False, text=True)

    output_dir = Path(args.output_dir_path)

    # Create the output files.
    # In this dummy example, we assume that input files include a file called 'preview_image.tiff',
    # and this program copies it as an output file.
    copy(Path(args.input_dir_path) / 'preview_image.tiff', output_dir / 'preview_image.tiff')

    # Also generate some example files.
    # Create a simple text file.
    (output_dir / 'results.txt').write_text('This is a test results file.\nLine 2\nLine 3\n')

    # Create a CSV file.
    (output_dir / 'coordinates.csv').write_text('x,y,z\n1,2,3\n4,5,6\n7,8,9\n')

    # Create subdirectories with files.
    subdir1 = output_dir / 'subfolder1'
    subdir1.mkdir()
    (subdir1 / 'nested_file.txt').write_text('This is in a subfolder.')

    subdir2 = output_dir / 'subfolder2' / 'deep'
    subdir2.mkdir(parents=True, exist_ok=True)
    (subdir2 / 'deep_file.txt').write_text('This is deeply nested.')

    # Create a large text file with repetitive content (highly compressible).
    large_text = "This is a test line.\n" * 10000
    (output_dir / 'large_text.txt').write_text(large_text)


if __name__ == "__main__":
    main()
