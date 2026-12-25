# BioMedCloud batch

Docker images that BioMedCloud runs on AWS Batch. See [BioMedCloud](https://github.com/BioMedCloud) for an overview of all components.

An image has two layers of code:

- `common/`, which is the same for every algorithm. It downloads and unzips the input file, runs the algorithm, reports the progress, and uploads the results to S3.
- `algorithms/<algorithm_name>/`, which is one algorithm. Only the example `mock` is stored in this repo.

It is used together with:

- [`algorithms`](https://github.com/BioMedCloud/algorithms), which stores the algorithm `two_d_gaussian`. The algorithm `inspr_biplane` will be added later;
- [`batch-infra`](https://github.com/BioMedCloud/batch-infra), which deploys the AWS Batch service that runs the images.

## Add an algorithm

Copy the folder of the algorithm from [`algorithms`](https://github.com/BioMedCloud/algorithms) into the folder `algorithms/` of this repo. For example, if both repos are next to each other, run:

```shell
cp -r ../algorithms/two_d_gaussian algorithms/
```

Git ignores everything in `algorithms/` except `mock`, so the copy is not committed to this repo.

To write a new algorithm, start from `algorithms/mock/`. The folder must contain:

- `Dockerfile`, which starts with `FROM cuda:latest`, the local base image built from `base_images/cuda.dockerfile`;
- `requirements.txt`, with fixed versions;
- `run.py`, which is called with `--config` (a JSON string), `--input-dir-path` and `--output-dir-path`.

`run.py` must write `preview_image.tiff` and one CSV file with the results to the output directory: `coordinates.csv` for localizations, or another name such as `predictions.csv`. Every file in the top level of the output directory is uploaded separately, and the whole directory is uploaded as `output.zip`. If `run.py` fails, it must return a nonzero exit code. To report the progress, call `/app/report_progress.py <percentage>`.

## Setup

Requires Docker, such as Docker Desktop. On Windows, run the shell scripts with Git Bash or WSL. Run all commands below from the root directory of the repo.

```shell
git config --local include.path ../.gitconfig   # apply the repo's .gitconfig (the path is relative to .git/config)
```

## Build and push to Amazon ECR

### Manually

Requires the AWS CLI, configured, and an ECR repository.

```shell
IMAGE=<aws_account_id>.dkr.ecr.<region>.amazonaws.com/<my-repository>:<tag>

./scripts/build_image.sh <algorithm_name> $IMAGE    # build the base image and the image of the algorithm
aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <aws_account_id>.dkr.ecr.<region>.amazonaws.com
docker push $IMAGE
```

The repository and the tag must match the ones in [`batch-infra`](https://github.com/BioMedCloud/batch-infra), where the tag is the name of the algorithm. See also the [Amazon ECR guide](https://docs.aws.amazon.com/AmazonECR/latest/userguide/docker-push-ecr-image.html).

With Docker Desktop on Linux, initialize `pass` before signing in, or you get [this error](https://github.com/docker/docker-credential-helpers/issues/140). See the [Docker docs](https://docs.docker.com/desktop/get-started/#signing-in-with-docker-desktop-for-linux).

### Automatically

Whenever a commit is pushed, CircleCI builds the image of one algorithm and pushes it to Amazon ECR with two tags: `<algorithm_name>`, and `<algorithm_name>-<commit>`, which identifies the exact version.

The algorithm is `mock` by default. To build another one, commit its folder to the repo that CircleCI builds (with `git add -f`, because Git ignores it), then trigger a pipeline with the parameter `algorithm`.

Set these environment variables in CircleCI, in the project settings or in the context `CircleCI_OIDC_Token`:

| Name | Value |
|---|---|
| `AWS_ACCOUNT_ID` | The 12-digit AWS account ID |
| `AWS_REGION` | The AWS region, for example `us-east-2` |
| `AWS_ECR_REPO` | The name of the ECR repository |
| `AWS_OIDC_ROLE_NAME` | The name of the IAM role that CircleCI assumes to push images |

The trust policy of the IAM role must accept only your own CircleCI project.

## Build and run locally

```shell
./scripts/build_image.sh <algorithm_name> myimage

docker run \
  --env IS_LOCAL_RUN=true \
  --env PAYLOAD='{"input_file_url":"<input_file_url>","config":{<contents_of_config>}}' \
  --env SECRET="$(cat secret.json)" \
  --mount type=bind,source=<input_directory_in_host>,target=/input \
  --mount type=bind,source=<output_directory_in_host>,target=/output \
  myimage
```

| Option | Description |
| --- | --- |
| `IS_LOCAL_RUN=true` | Marks a local run. |
| `PAYLOAD` | Input parameters. `input_file_url` is optional when the input files are in the `/input` mount. |
| `SECRET` | Secret such as credentials, read from `secret.json`. Optional if it is not used. |
| `/input` mount | Folder on your computer with the input files. |
| `/output` mount | Folder on your computer that receives the output. |

There are two ways to give the input:

- **Folder**: put the unzipped input files in `<input_directory_in_host>`, and leave out `input_file_url` and `SECRET`. This is the fastest way while developing an algorithm.
- **URL**: give `input_file_url`. This tests the download, so make it work before running the image on AWS.

If `input_file_url` is an S3 URI, add `--env-file .env` with a `.env` file that contains `AWS_ACCESS_KEY_ID=...` and `AWS_SECRET_ACCESS_KEY=...`. This is needed only locally: on AWS, AWS provides the access.

## Run on AWS

1. Push the image to Amazon ECR.
2. Deploy AWS Batch with [`batch-infra`](https://github.com/BioMedCloud/batch-infra).
3. Get `secret.json` and upload it to AWS Secrets Manager with `upsert_secret.sh`.

Then submit a job in the AWS console, or let the backend submit it.

## Dependencies

The versions of the Python packages in `common/requirements.txt` and the digest of the CUDA base image are fixed. To change a Python package, edit `common/requirements.in` and run the command at the top of that file.

The versions are fixed after the benchmarks of the paper were run, so they can differ from the ones used in the benchmarks.

## License

Licensed under the [Apache License 2.0](LICENSE).
