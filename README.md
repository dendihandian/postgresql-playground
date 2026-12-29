# PostgreSQL Playground

A local PostgreSQL 18 server with [pgweb](https://github.com/sosedoff/pgweb), a browser-based database client, run with Docker Compose.

## Services

| Service    | Image                    | Container      | Address on your machine         |
| ---------- | ------------------------ | -------------- | ------------------------------- |
| `postgres` | `postgres:18.3-alpine3.23` | `ppl_postgres` | `localhost:<DB_PORT>`           |
| `pgweb`    | `sosedoff/pgweb:0.17.0`  | `ppl_pgweb`    | `http://localhost:<PGWEB_PORT>` |

## Requirements

- Docker with Docker Compose v2 (`docker compose`)

## Setup

1. From the repository directory, create your `.env` file:

   ```sh
   cp .env.example .env
   ```

2. Edit `.env`. Set `POSTGRES_PASSWORD`, and add a `DB_PORT` line, which is not in `.env.example`:

   ```sh
   DB_PORT=5432
   ```

3. Build and start the services:

   ```sh
   docker compose up -d --build
   ```

4. Check that both containers are running:

   ```sh
   docker compose ps
   ```

## Configuration

| Variable            | Description                                                                             | Example    |
| ------------------- | --------------------------------------------------------------------------------------- | ---------- |
| `POSTGRES_USER`     | Superuser name                                                                          | `admin`    |
| `POSTGRES_PASSWORD` | Superuser password. Required: PostgreSQL will not initialize without it                 |            |
| `POSTGRES_DATABASE` | Database created on first start                                                         | `postgres` |
| `DB_PORT`           | Port for PostgreSQL on your machine. If unset, Docker picks a random one                | `5432`     |
| `PGWEB_PORT`        | Port for pgweb on your machine                                                          | `8081`     |
| `POSTGRES_PORT`     | Not currently used; only referenced by the commented-out pgweb settings                 | `5432`     |

The user, password and database name apply only when the data directory is first created. To change them through `.env` later, [reset the database](#reset-the-database).

## Connecting

### pgweb

Open `http://localhost:<PGWEB_PORT>` and enter:

| Field    | Value                       |
| -------- | --------------------------- |
| Host     | `postgres`                  |
| Port     | `5432`                      |
| Username | Your `POSTGRES_USER`        |
| Password | Your `POSTGRES_PASSWORD`    |
| Database | Your `POSTGRES_DATABASE`    |
| SSL mode | `disable`                   |

Use `postgres`, not `localhost`, as the host: pgweb connects from inside the Docker network.

### psql

This uses the client inside the container, so you don't need `psql` installed:

```sh
docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

### Other clients

Connect to `localhost` on `DB_PORT` with the credentials from `.env`.

## Common commands

```sh
docker compose logs -f postgres   # Follow the PostgreSQL logs
docker compose stop               # Stop the containers
docker compose up -d              # Start them again
docker compose down               # Remove the containers, keep the data
```

## Data

Database files are stored in `services/postgres/.volume`, which Git ignores. They survive `docker compose down`.

### Reset the database

**This permanently deletes all data in the playground.**

```sh
docker compose down
rm -rf services/postgres/.volume
docker compose up -d
```

## Project structure

```text
.
├── .env.example
├── docker-compose.yml
└── services
    ├── pgweb
    │   └── Dockerfile
    └── postgres
        └── Dockerfile
```
