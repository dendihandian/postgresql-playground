# PostgreSQL Playground

A local PostgreSQL 18 server with [pgweb](https://github.com/sosedoff/pgweb), a browser-based database client, and [PostgREST](https://github.com/PostgREST/postgrest), which serves the database as a REST API. A small React app, Playground UI, lets you try the API from the browser. Everything runs with Docker Compose.

## Services

| Service    | Image                    | Container      | Address on your machine         |
| ---------- | ------------------------ | -------------- | ------------------------------- |
| `postgres` | `postgres:18.3-alpine3.23` | `ppl_postgres` | `localhost:<DB_PORT>`           |
| `pgweb`    | `sosedoff/pgweb:0.17.0`  | `ppl_pgweb`    | `http://localhost:<PGWEB_PORT>` |
| `postgrest` | `postgrest/postgrest:v18.0` | `ppl_postgrest` | `http://localhost:<POSTGREST_PORT>` |
| `playground_ui` | Built from `services/playground_ui` | `ppl_playground_ui` | `http://localhost:<PLAYGROUND_UI_PORT>` |

## Requirements

- Docker with Docker Compose v2 (`docker compose`)

## Setup

1. From the repository directory, create your `.env` file:

   ```sh
   cp .env.example .env
   ```

2. Edit `.env`. Set `POSTGRES_PASSWORD` and `POSTGREST_DB_PASSWORD`, and add a `DB_PORT` line, which is not in `.env.example`:

   ```sh
   DB_PORT=5432
   ```

3. Build and start the services:

   ```sh
   docker compose up -d --build
   ```

4. Check that all four containers are running:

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
| `POSTGREST_PORT` | Port for the REST API on your machine | `3000` |
| `POSTGREST_DB_PASSWORD` | Password for `authenticator`, the role PostgREST logs in as. Required: Compose will not start without it | |
| `PLAYGROUND_UI_PORT` | Port for Playground UI on your machine | `8080` |

`POSTGRES_USER`, `POSTGRES_PASSWORD` and `POSTGRES_DATABASE` apply only when the data directory is first created. To change them through `.env` later, [reset the database](#reset-the-database).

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

## REST API

PostgREST exposes the tables, views and functions in the `api` schema. Other schemas, including `public`, are not exposed.

Create a table, for example in pgweb or `psql`:

```sql
CREATE TABLE api.todos (
  id   int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  task text NOT NULL
);
INSERT INTO api.todos (task) VALUES ('Try PostgREST');
```

Then query it. New tables are picked up automatically:

```sh
curl "http://localhost:3000/todos"
curl "http://localhost:3000/todos?task=ilike.*postgrest*&select=id,task"
```

The root URL, `http://localhost:3000/`, returns an OpenAPI description of the API.

Requests run as the `web_anon` role, which can only read tables. To allow anonymous writes to a table, grant them explicitly:

```sql
GRANT INSERT, UPDATE, DELETE ON api.todos TO web_anon;
```

The API has no authentication, so anyone who can reach the port can use whatever `web_anon` is allowed to do.

### Adding PostgREST to an existing database

`services/postgrest/setup.sh` creates the schema and roles automatically, but only when the data directory is first created. If you already have data, or you change `POSTGREST_DB_PASSWORD`, run it yourself. It keeps your data and is safe to repeat:

```sh
docker compose up -d --build
docker compose exec postgres /docker-entrypoint-initdb.d/postgrest.sh
docker compose restart postgrest
```

## Playground UI

Open `http://localhost:<PLAYGROUND_UI_PORT>` and choose **PostgREST Playground** from the menu. You can:

- Browse the tables, views and functions in the `api` schema
- Read rows with column selection, filters, ordering and paging
- Insert, update and delete rows, and call functions
- Copy any request as a `curl` command

Inserts, updates and deletes fail with a permission error until you [grant them to `web_anon`](#rest-api). After changing the database schema, select **Refresh**.

### Developing the UI

Rebuild the container after a change:

```sh
docker compose up -d --build playground_ui
```

Or run the development server, which reloads as you edit. It needs Node.js 22.12 or later, and PostgREST running:

```sh
cd services/playground_ui
npm install
npm run dev
```

If PostgREST is not on port 3000, set its address: `POSTGREST_URL=http://localhost:<POSTGREST_PORT> npm run dev`.

To add a page to the menu, add an entry to `MENU` in `src/App.jsx`.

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
    ├── playground_ui
    │   ├── Dockerfile
    │   ├── nginx.conf
    │   └── src
    ├── postgres
    │   └── Dockerfile
    └── postgrest
        ├── Dockerfile
        └── setup.sh
```
