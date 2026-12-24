#!/bin/bash
# Build the base image, and then the image of one algorithm.
# Usage: ./scripts/build_image.sh <algorithm_name> <image_name>
set -euo pipefail

if [ $# -ne 2 ]; then
    echo "Usage: $0 <algorithm_name> <image_name>" >&2
    exit 1
fi

algorithm=$1
image=$2

cd "$(dirname "$0")/.."

if [ ! -f "algorithms/${algorithm}/Dockerfile" ]; then
    echo "algorithms/${algorithm}/Dockerfile doesn't exist." >&2
    echo "Copy the folder of the algorithm into algorithms/ first (see README.md)." >&2
    exit 1
fi

# The Dockerfiles of the algorithms start with `FROM cuda:latest`, which is this local image.
docker build --platform linux/amd64 -f base_images/cuda.dockerfile -t cuda:latest .
docker build --platform linux/amd64 -t "${image}" "algorithms/${algorithm}/"
