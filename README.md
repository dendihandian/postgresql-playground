# PostgreSQL Playground

A local PostgreSQL 18 server with [pgweb](https://github.com/sosedoff/pgweb), a browser-based database client, and [PostgREST](https://github.com/PostgREST/postgrest), which serves the database as a REST API. A small React app, Playground UI, lets you try the API from the browser, and a data generator keeps adding dummy web traffic to query. Everything runs with Docker Compose.

## Services

| Service    | Image                    | Container      | Address on your machine         |
| ---------- | ------------------------ | -------------- | ------------------------------- |
| `postgres` | `postgres:18.3-alpine3.23` | `ppl_postgres` | `localhost:<DB_PORT>`           |
| `pgweb`    | `sosedoff/pgweb:0.17.0`  | `ppl_pgweb`    | `http://localhost:<PGWEB_PORT>` |
| `postgrest` | `postgrest/postgrest:v18.0` | `ppl_postgrest` | `http://localhost:<POSTGREST_PORT>` |
| `playground_ui` | Built from `services/playground_ui` | `ppl_playground_ui` | `http://localhost:<PLAYGROUND_UI_PORT>` |
| `data_generator` | Built from `services/data_generator` | `ppl_data_generator` | `http://localhost:<DATA_GENERATOR_PORT>` |

## Requirements

- Docker with Docker Compose v2 (`docker compose`)
- Internet access from inside containers for the first build, which downloads packages

### Minimum resources

| Resource | Minimum | Recommended |
| --- | --- | --- |
| CPU | 2 cores | 2 cores |
| Memory available to Docker | 1 GB | 2 GB |
| Free disk space | 2 GB | 5 GB |

On macOS and Windows, these limits apply to the virtual machine Docker runs in, which you can change in your Docker app's settings. The disk space covers images, build files and data at the default row limits.

### Usage per service

| Service | Memory | CPU | Image on disk |
| --- | --- | --- | --- |
| `postgres` | 50 MB | under 1% | 280 MB |
| `data_generator` | 80 MB | under 1% | 250 MB |
| `postgrest` | 50 MB | under 1% | 25 MB |
| `pgweb` | 25 MB | under 1% | 180 MB |
| `playground_ui` | 5 MB | under 1% | 65 MB |
| **Total** | **about 210 MB** | **under 5%** | **about 800 MB** |

These are approximate figures, measured on an Apple silicon Mac with 2 cores and 1 GB of memory for Docker, at the default data rates and with nobody using the services. CPU is a share of one core. Expect more memory and CPU with heavy queries or higher data rates.

The generated data stays small: about 300 bytes per page view or taxi trip and 400 bytes per product, including indexes. At the default limits that is roughly 65 MB, on top of about 40 MB for an empty database.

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

4. Check that all five containers are running:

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
| `DATA_GENERATOR_PORT` | Port for the data generator on your machine | `8000` |
| `DATA_GENERATOR_ROWS_PER_SECOND` | Average number of page views to add per second. `0` adds none, but at least one table needs a rate above 0 | `1` |
| `DATA_GENERATOR_MAX_ROWS` | Rows to keep in `api.user_traffic`; older rows are deleted. `0` keeps everything | `100000` |
| `DATA_GENERATOR_PRODUCTS_PER_MINUTE` | Average number of products to add per minute. `0` adds none after the first | `6` |
| `DATA_GENERATOR_MAX_PRODUCTS` | Rows to keep in `api.product`; older rows are deleted. `0` keeps everything | `10000` |
| `DATA_GENERATOR_YELLOW_TRIPS_PER_MINUTE` | Average number of taxi trips to add per minute. `0` adds none | `30` |
| `DATA_GENERATOR_MAX_YELLOW_TRIPS` | Rows to keep in `api.yellow_tripdata`; older rows are deleted. `0` keeps everything | `100000` |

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
cd services/playground_ui/src
npm install
npm run dev
```

If PostgREST is not on port 3000, set its address: `POSTGREST_URL=http://localhost:<POSTGREST_PORT> npm run dev`.

To add a page to the menu, add an entry to `MENU` in `services/playground_ui/src/app/App.jsx`.

## Data generator

A Python server that simulates visitors browsing an online shop, and New York taxi trips. It starts with the other services, creates its tables through [migrations](#database-migrations), and keeps filling the first three:

- `api.user_traffic`: one row per page view, about one per second by default
- `api.product`: the shop's products, about one every 10 seconds by default
- `api.yellow_tripdata`: New York taxi trips, about one every 2 seconds by default
- `api.taxi_zone_lookup`: names of the 265 New York taxi zones, loaded once by a migration

### `api.user_traffic`

| Column | Description |
| --- | --- |
| `id`, `accessed_at` | Row id and time of the page view |
| `session_id` | Visit the page view belongs to. A visit has 1 to 15 page views |
| `user_id`, `full_name`, `email` | Logged-in user, or null for an anonymous visitor. Each of the 1,000 users keeps the same details and home city |
| `ip_address` | From `198.18.0.0/15`, a range reserved for testing |
| `country`, `city`, `latitude`, `longitude` | Visitor's location |
| `page_url`, `referrer` | Page viewed, and where the visitor came from |
| `status_code`, `response_time_ms` | Result and speed of the request |
| `device_type`, `os`, `browser`, `language` | Visitor's device and settings |

### `api.product`

| Column | Description |
| --- | --- |
| `id`, `sku`, `barcode` | Identifiers. Barcodes start with 2, which is reserved for internal use |
| `name`, `description`, `category`, `brand`, `color` | What the product is. `color` is null for books |
| `price`, `cost`, `currency` | Selling price and purchase cost, in USD |
| `stock_quantity`, `weight_grams` | Units in stock (some products are sold out) and shipping weight |
| `rating`, `review_count` | Average rating from 1 to 5, null without reviews |
| `is_active` | Whether the product is on sale |
| `created_at`, `updated_at` | When the row was added. The generator does not change products afterwards |

Visitors browse the 200 newest products, so product pages in `api.user_traffic` can be joined to `api.product`.

### `api.yellow_tripdata`

Made-up trips in the format of the [NYC TLC yellow taxi records](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page), with every field of the [official data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf) plus an `id`.

| Column | Description |
| --- | --- |
| `vendorid` | Company that provided the record: 1, 2, 6 or 7 |
| `tpep_pickup_datetime`, `tpep_dropoff_datetime` | Start and end of the trip, in New York time |
| `passenger_count`, `trip_distance` | Passengers, and distance in miles |
| `pulocationid`, `dolocationid` | Pickup and dropoff zones, from [`api.taxi_zone_lookup`](#apitaxi_zone_lookup). The generator uses 31 of them |
| `ratecodeid` | Rate, such as 1 for standard and 2 for JFK |
| `payment_type` | 0 Flex Fare, 1 credit card, 2 cash, 3 no charge, 4 dispute, 5 unknown, 6 voided |
| `fare_amount`, `extra`, `mta_tax`, `tip_amount`, `tolls_amount`, `improvement_surcharge`, `congestion_surcharge`, `airport_fee`, `cbd_congestion_fee` | Parts of the price, in USD |
| `total_amount` | Sum of the parts |
| `store_and_fwd_flag` | `Y` if the vehicle was offline and sent the record later |
| `request_source` | Origin of trips booked in an app, otherwise null |

Column comments in the database list all the codes. Fares follow the [published taxi rates](https://www.nyc.gov/site/tlc/passengers/taxi-fare.page), but distances, tolls and the mix of trips are estimates, so do not use this data to draw conclusions about real taxis. For trips with payment type 0, `passenger_count`, `ratecodeid`, `store_and_fwd_flag`, `congestion_surcharge` and `airport_fee` are null.

### `api.taxi_zone_lookup`

The official [TLC taxi zone list](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zone_lookup.csv), unchanged. It is fixed reference data, so the generator does not add to it and it cannot be paused.

| Column | Description |
| --- | --- |
| `locationid` | Zone number, 1 to 265 |
| `borough` | Borough, or `EWR` for Newark Airport |
| `zone` | Zone name, such as `JFK Airport` |
| `service_zone` | `Yellow Zone`, `Boro Zone`, `Airports` or `EWR` |

Zones 264 and 265 stand for unknown places and places outside the city, and contain the text `N/A` in some columns.

Foreign keys link `api.yellow_tripdata` to this table, so PostgREST can return the zone names with each trip:

```sh
curl 'http://localhost:3000/yellow_tripdata?select=id,total_amount,pickup:taxi_zone_lookup!pulocationid(borough,zone),dropoff:taxi_zone_lookup!dolocationid(borough,zone)&limit=5'
```

User details, cities, brands and colors come from [Faker](https://github.com/joke2k/faker). Email addresses use reserved example domains.

### Example queries

The most viewed pages in the last hour:

```sql
SELECT page_url, count(*) AS views, count(DISTINCT session_id) AS sessions
FROM api.user_traffic
WHERE accessed_at > now() - interval '1 hour'
GROUP BY page_url
ORDER BY views DESC
LIMIT 10;
```

The most viewed products:

```sql
SELECT p.id, p.name, p.price, count(*) AS views
FROM api.user_traffic t
JOIN api.product p ON p.id = substring(t.page_url FROM '/product/(\d+)$')::bigint
GROUP BY p.id
ORDER BY views DESC
LIMIT 10;
```

Taxi trips and income per hour:

```sql
SELECT date_trunc('hour', tpep_pickup_datetime) AS hour,
       count(*) AS trips,
       round(avg(trip_distance), 2) AS avg_miles,
       sum(total_amount) AS income
FROM api.yellow_tripdata
GROUP BY hour
ORDER BY hour DESC;
```

The busiest pickup zones:

```sql
SELECT z.borough, z.zone, count(*) AS trips, round(avg(t.total_amount), 2) AS avg_total
FROM api.yellow_tripdata t
JOIN api.taxi_zone_lookup z ON z.locationid = t.pulocationid
GROUP BY z.locationid
ORDER BY trips DESC
LIMIT 10;
```

### Controlling the generator

You can pause and resume each table separately, from the command line or over HTTP. A running generator picks up the change within about a second.

```sh
docker compose run --rm data_generator python cli.py tables                # List the tables and their state
docker compose run --rm data_generator python cli.py pause product         # Pause one table
docker compose run --rm data_generator python cli.py resume product        # Resume it
docker compose run --rm data_generator python cli.py pause                 # Pause all tables
```

The same over HTTP, with interactive API docs at `http://localhost:<DATA_GENERATOR_PORT>/docs`:

```sh
curl http://localhost:8000/                                # Status, including the last error
curl -X POST "http://localhost:8000/pause?table=product"   # Pause one table
curl -X POST http://localhost:8000/resume                  # Resume all tables
```

The setting is stored in the database, in `data_generator.table_config`, so a paused table stays paused after a restart. The REST API does not expose that schema. To turn the generator off completely, run `docker compose stop data_generator`.

To change the rates or row limits, edit `.env` and run `docker compose up -d data_generator`. Traffic rows are trimmed in batches, so that table can briefly go slightly over the limit.

### Code structure

Each table has its own file in `services/data_generator/src/tables`. Paths below are relative to `src`:

| File | Purpose |
| --- | --- |
| `tables/user_traffic.py` | Data for `api.user_traffic` |
| `tables/product.py` | Data for `api.product` |
| `tables/yellow_tripdata.py` | Data for `api.yellow_tripdata` |
| `tables/base.py` | What all tables share: inserting rows and applying the row limit |
| `tables/__init__.py` | List of tables, with their rates and limits from the environment |
| `migrations/data` | Data loaded by migrations, such as the taxi zones |
| `generator.py` | Background thread that runs migrations and decides which table gets the next row |
| `main.py` | HTTP server |
| `cli.py` | Commands to [pause and resume tables](#controlling-the-generator) and [manage migrations](#migration-commands) |
| `table_config.py` | Reads and changes which tables are paused |
| `version_table.py` | Keeps Alembic's version table in the `data_generator` schema |

The `src` folder is mounted into the container, so code changes only need a restart:

```sh
docker compose restart data_generator
```

Dependencies are managed with [uv](https://docs.astral.sh/uv/) and installed from `uv.lock` when the image is built. To add one, run this and rebuild:

```sh
docker run --rm -v ./services/data_generator/src:/app -w /app \
  astral/uv:0.14-python3.14-trixie-slim uv add --no-sync <package>
```

To add a table:

1. Create its [migration](#database-migrations).
2. Add a file in `tables` with a subclass of `Table` that sets `name` and returns a row from `new_row()`.
3. Add it to `TABLE_NAMES` and `create_tables()` in `tables/__init__.py`. To make its rate or limit configurable, also add the variables to `docker-compose.yml` and `.env`.

### Database migrations

The tables are managed with [Alembic](https://alembic.sqlalchemy.org/). Migrations live in `services/data_generator/src/migrations/versions`, and any that are pending run automatically when the service starts. Alembic records the current migration in `data_generator.alembic_version`.

To change a table:

1. Create a migration file:

   ```sh
   docker compose run --rm --no-deps --user "$(id -u):$(id -g)" \
     data_generator alembic revision --rev-id 0006 -m "add column"
   ```

2. Fill in `upgrade()` and `downgrade()` in the new file. If you add a column that the generator should fill, also add it to `new_row()` in that table's file in `tables`.
3. Restart the service, which applies it:

   ```sh
   docker compose restart data_generator
   ```

#### Migration commands

`cli.py`, built with [Typer](https://github.com/fastapi/typer), also manages the migrations:

| Command | What it does |
| --- | --- |
| `status` | Lists all migrations and whether they are applied |
| `migrate` | Applies all pending migrations |
| `rollback` | Undoes the latest migration, after asking to confirm. `--steps 2` undoes two, and `--yes` skips the question |

```sh
docker compose run --rm data_generator python cli.py status
docker compose run --rm data_generator python cli.py migrate
```

Rolling back can delete data: undoing `0005` deletes `api.taxi_zone_lookup`, undoing `0004` deletes `api.yellow_tripdata`, undoing `0003` deletes the pause settings, undoing `0002` deletes `api.product`, and undoing `0001` deletes `api.user_traffic`. Stop the service first, because `rollback` refuses to run while the generator is connected:

```sh
docker compose stop data_generator
docker compose run --rm data_generator python cli.py rollback
```

The service applies all pending migrations when it starts, including any you rolled back. To keep one undone, change or delete its file before starting the service again.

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
    ├── data_generator
    │   ├── Dockerfile
    │   └── src
    │       ├── alembic.ini
    │       ├── cli.py
    │       ├── generator.py
    │       ├── main.py
    │       ├── migrations
    │       ├── pyproject.toml
    │       ├── table_config.py
    │       ├── tables
    │       ├── uv.lock
    │       └── version_table.py
    ├── pgweb
    │   └── Dockerfile
    ├── playground_ui
    │   ├── Dockerfile
    │   └── src
    │       ├── app
    │       ├── index.html
    │       ├── nginx.conf
    │       ├── package.json
    │       └── vite.config.js
    ├── postgres
    │   └── Dockerfile
    └── postgrest
        ├── Dockerfile
        └── setup.sh
```
