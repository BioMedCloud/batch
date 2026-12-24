# BioMedCloud Batch

This is the code repo for the Docker images that BioMedCloud runs on AWS Batch. See [BioMedCloud](https://github.com/BioMedCloud) for an overview of all components.

An image has two layers of code:

- `common/`, which is the same for every algorithm. It downloads and unzips the input file, runs the algorithm, reports the progress, and uploads the results to S3.
- `algorithms/<algorithm_name>/`, which is one algorithm. Only the example `mock` is stored in this repo.

It is used together with:

- the algorithms `two_d_gaussian` and `inspr_biplane`, whose code is not published yet;
- [`BioMedCloud-batch-infra`](https://github.com/BioMedCloud/BioMedCloud-batch-infra), which deploys the AWS Batch service that runs the images.

## Add an algorithm

Copy the folder of the algorithm into `algorithms/`. For example:

```shell
# Run from the root directory of the repo
cp -r <path_to_the_algorithms>/two_d_gaussian algorithms/
```

Git ignores everything in `algorithms/` except `mock`, so the copy is not committed to this repo.

To write a new algorithm, start from `algorithms/mock/`. The folder must contain:

- `Dockerfile`, which starts with `FROM cuda:latest`, the local base image built from `base_images/cuda.dockerfile`;
- `requirements.txt`, with fixed versions;
- `run.py`, which is called with `--config` (a JSON string), `--input-dir-path` and `--output-dir-path`.

`run.py` must write `preview_image.tiff` and `coordinates.csv` to the output directory. These two files are uploaded separately, and the whole output directory is uploaded as `output.zip`. To report the progress, call `/app/report_progress.py <percentage>`.

## Preparations for development

Install Docker, for example, Docker Desktop, which includes many Docker products. On Windows, run the shell scripts in this repo with Git Bash or WSL.

To apply the repository-specific configuration stored in `.gitconfig`, run

```shell
git config --local include.path ../.gitconfig
```

(The `include.path` is relative to the `.git/config` file.)

## Build and push a Docker image to the Amazon ECR private repository

### Manually

**Prerequisite**: AWS CLI installed and configured.

Suppose you want to build the image for the algorithm stored in `algorithms/<algorithm_name>/`.

Build the base image and the final image (using AWS ECR's tag format):

```shell
# Run from the root directory of the repo
./scripts/build_image.sh <algorithm_name> <aws_account_id>.dkr.ecr.<region>.amazonaws.com/<my-repository>:<tag>
```

The repository and the tag must match the ones in [`BioMedCloud-batch-infra`](https://github.com/BioMedCloud/BioMedCloud-batch-infra), where the tag is the name of the algorithm.

**Note for Docker Desktop on Linux**: Before signing in to Docker Desktop for Linux, you must initialize `pass`. Otherwise will run into [error about pass](https://github.com/docker/docker-credential-helpers/issues/140). Follow the instructions in [Docker doc](https://docs.docker.com/desktop/get-started/#signing-in-with-docker-desktop-for-linux).

Follow the instructions in [Amazon ECR doc](https://docs.aws.amazon.com/AmazonECR/latest/userguide/docker-push-ecr-image.html). To push the image to a repository:

```shell
aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <aws_account_id>.dkr.ecr.<region>.amazonaws.com

docker push <aws_account_id>.dkr.ecr.<region>.amazonaws.com/<my-repository>:<tag>
```

Remember to create the repository first, on AWS ECR.

### Automatically

Whenever a commit is pushed, CircleCI builds the image of one algorithm and pushes it to Amazon ECR with two tags: `<algorithm_name>`, and `<algorithm_name>-<commit>`, which identifies the exact version.

The algorithm is `mock` by default. To build another one, its folder must be committed to the repo that CircleCI builds (use `git add -f`, because Git ignores it). Then trigger a pipeline with the parameter `algorithm`.

Set these environment variables in CircleCI, in the project settings or in the context `CircleCI_OIDC_Token`:

| Name | Value |
|---|---|
| `AWS_ACCOUNT_ID` | The 12-digit AWS account ID |
| `AWS_REGION` | The AWS region, for example `us-east-2` |
| `AWS_ECR_REPO` | The name of the ECR repository |
| `AWS_OIDC_ROLE_NAME` | The name of the IAM role that CircleCI assumes to push images |

The trust policy of the IAM role must accept only your own CircleCI project.

## Build and run locally

Suppose you want to build the image for the algorithm stored in `algorithms/<algorithm_name>/`.

Build the base image and the final image:

```shell
# Run from the root directory of the repo
./scripts/build_image.sh <algorithm_name> myimage
```

(Since we don't need to push the image to Amazon ECR, we can give it a simple tag.)

Run it locally, with values of environment variables and bind mounts:

```shell
docker run \
--env IS_LOCAL_RUN=true \
--env PAYLOAD='{"input_file_url":"<input_file_url>","config":{<contents_of_config>}}' \
--env SECRET="$(cat secret.json)" \
--mount type=bind,source=<input_directory_in_host>,target=/input \
--mount type=bind,source=<output_directory_in_host>,target=/output \
myimage
```

- The environment variable `IS_LOCAL_RUN` indicates whether it's locally run.
- The environment variable `PAYLOAD` contains the input parameters. Note that `input_file_url` is optional if input files are given via the bind mount.
- The environment variable `SECRET` contains the secret, e.g. credentials. It is optional if the secret is not going to be used. The part `$(cat secret.json)` is a way for us to load the value from a file instead of spelling out the (very long) value.
- The first bind mount synchronizes a directory in the host with the input directory in the container, allowing us to feed input files into the container without providing it with an input file url.
- The second bind mount synchronizes a directory in the host with the output directory in the container,
  allowing us to view the output file(s) conveniently.

More specifically, there are two ways to use the command above to feed the input files into the container:
1. Put the input files (without zipping) in a directory on your host computer (`<input_directory_in_host>`), and then use the following command. In this case `input_file_url` and `SECRET` are not needed. This way is convenient for the algorithm developer because it avoids uploading/downloading and zipping/unzipping.
    ```shell
    docker run \
    --env IS_LOCAL_RUN=true \
    --env PAYLOAD='{"config":{<contents_of_config>}}' \
    --mount type=bind,source=<input_directory_in_host>,target=/input \
    --mount type=bind,source=<output_directory_in_host>,target=/output \
    myimage
    ```

2. Prepare the input file URL, and then use the following command. This way is useful for testing whether downloading works. This command has to work in order for the container to work on AWS. Therefore, please try this command before trying to run the container on AWS.
    ```shell
    docker run \
    --env IS_LOCAL_RUN=true \
    --env PAYLOAD='{"input_file_url":"<input_file_url>","config":{<contents_of_config>}}' \
    --env SECRET="$(cat secret.json)" \
    --mount type=bind,source=<input_directory_in_host>,target=/input \
    --mount type=bind,source=<output_directory_in_host>,target=/output \
    myimage
    ```


If you use an S3 URI as `input_file_url`, you need to provide AWS credentials through environment variables. (Note that you need to do this only when you run the container locally; you don't need to worry about this when the container runs on AWS --- AWS will handle this automatically.) Put the following lines in the `.env` file. Then add the option `--env-file .env` to `docker run` command.

```
AWS_ACCESS_KEY_ID=<aws_access_key_id>
AWS_SECRET_ACCESS_KEY=<aws_secret_access_key>
```

## Run on AWS

Preparations for running an image on AWS Batch:

- push the image to AWS ECR;
- deploy AWS Batch service according to [`BioMedCloud-batch-infra`](https://github.com/BioMedCloud/BioMedCloud-batch-infra);
- acquire `secret.json`, and then run `upsert_secret.sh` to upload secret to AWS Secrets Manager.

You can submit an AWS Batch job manually on AWS console. You can also let the backend submit an AWS Batch job.

## Dependencies

The versions of the Python packages in `common/requirements.txt` and the digest of the CUDA base image are fixed. To change a Python package, edit `common/requirements.in` and run the command at the top of that file.

The versions are fixed after the benchmarks of the paper were run, so they can differ from the ones used in the benchmarks.

## License

Apache License 2.0. See [LICENSE](LICENSE).
