#!/bin/bash

# Check whether the secret already exists.
# Suppress both stdout and stderr here because only the return code is useful.
if aws secretsmanager describe-secret --secret-id container >/dev/null 2>&1; then
    echo "The secret already exists, updating..."
    # Load the parameter `secret-string` from a file.
    aws secretsmanager put-secret-value \
        --secret-id container \
        --secret-string file://secret.json
else
    echo "The secret does not exist, creating..."
    aws secretsmanager create-secret \
        --name container \
        --description "Secret for the container" \
        --secret-string file://secret.json
fi
