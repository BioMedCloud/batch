# The digest fixes the exact image, because a tag can be moved.
FROM nvidia/cuda:12.4.1-devel-ubuntu22.04@sha256:da6791294b0b04d7e65d87b7451d6f2390b4d36225ab0701ee7dfec5769829f5

# Prevent building process from being blocked by interactive prompts.
ENV DEBIAN_FRONTEND=noninteractive

# Ubuntu 22.04's default Python version is 3.10.
RUN apt-get update -q \
    && apt-get install -yq \
        python3 \
        python3-pip \
        curl \
        cmake \
        libgl1-mesa-glx \
        libglib2.0-0 \
    && apt-get clean

# Check the results of installation.
RUN python3 --version && python3 -m pip --version

# Copy only the requirements.txt first.
COPY /common/requirements.txt /app/requirements.txt

# Install Python packages.
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy the rest of the application code.
COPY /common /app

# It seems we don't even need `chmod +x` when the file has a shebang line, but add it just to play it safe.
RUN chmod -R +x /app

CMD ["python3", "-m", "app.app"]
