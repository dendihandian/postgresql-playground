---
name: python-slim-uv
description: Standard setup for Python services in this repository, using slim Docker images and the uv package manager. Use when creating a Python service, writing or changing its Dockerfile, or adding, removing or upgrading Python dependencies.
---

# Python services: slim image and uv

- Base every Python image on Debian slim. Do not use the full or Alpine images.
- Manage dependencies with uv, in `pyproject.toml` and `uv.lock`. Do not use
  pip, Poetry, Pipenv or `requirements.txt`.

## Choose the base image

Prefer an official image from Docker Hub that already has both. Astral publishes
`astral/uv`, with tags in this form:

    astral/uv:<uv version>-python<python version>-trixie-slim
    astral/uv:0.14-python3.14-trixie-slim

1. Check that the tag exists before using it:

   ```sh
   docker buildx imagetools inspect astral/uv:0.14-python3.14-trixie-slim
   ```

2. Pin the uv and Python minor versions. Do not use `latest` or a tag without a
   uv version.
3. Only if no suitable tag exists, start from the official Python image and copy
   uv in:

   ```dockerfile
   FROM python:3.14-slim
   COPY --from=astral/uv:0.14 /uv /uvx /bin/
   ```

Do not install uv with pip or a `curl` script, and do not use third-party images.

## Layout

Keep only `Dockerfile` in the service's folder and everything else in `src`,
including `pyproject.toml`, `uv.lock` and `.dockerignore`. In `docker-compose.yml`,
build from `src` and mount it at `/app`, so code changes only need a restart:

```yaml
build:
  context: ./services/<service>/src
  dockerfile: ../Dockerfile
volumes:
  - ./services/<service>/src:/app
```

## Dockerfile

```dockerfile
FROM astral/uv:0.14-python3.14-trixie-slim
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_NO_DEV=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=0
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project
COPY . .
ENV PATH="/opt/venv/bin:$PATH"
USER nobody
CMD ["python", "main.py"]
```

- Copy the two dependency files before the code, so code changes do not
  reinstall dependencies.
- Keep `--locked`. It fails the build when `uv.lock` is out of date.
- Keep the environment in `/opt/venv`, so mounting the code over `/app` does not
  hide it.
- Start the program directly, not with `uv run`, which would try to sync at startup
  as a user who cannot write to the environment.
- List `**/.venv` and `**/__pycache__` in `.dockerignore`. A `.venv` from the host
  does not work in the image.

## Dependencies

Run uv in the same image the service uses, from the service's `src` folder:

```sh
docker run --rm -v "$PWD:/app" -w /app astral/uv:0.14-python3.14-trixie-slim \
  uv add --no-sync fastapi
```

The other commands work the same way:

```sh
uv init --bare --python 3.14        # New service: creates pyproject.toml
uv add --no-sync fastapi            # Add
uv add --no-sync --dev pytest       # Add for development only
uv remove --no-sync fastapi         # Remove
uv lock --upgrade-package fastapi   # Upgrade one package
```

`--no-sync` updates `pyproject.toml` and `uv.lock` without creating a `.venv`.
You can also run these with uv on the host. It downloads the required Python
version first if the host does not have it.

Commit `pyproject.toml` and `uv.lock` together. Never edit `uv.lock` by hand.

## Existing services that use pip

Convert a service when the user asks for it. If you are changing its
dependencies for another reason, suggest converting it first. To convert:

1. Run `uv init --bare --python 3.14`, then `uv add --no-sync -r requirements.txt`.
2. Delete `requirements.txt` and switch to the Dockerfile above, keeping the
   service's own `CMD`.
3. Build the image, start the service and check that it works.
4. Update the README where it mentions the old files.
