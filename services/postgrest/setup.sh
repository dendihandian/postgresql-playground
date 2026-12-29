#!/bin/sh
# Creates the schema and roles PostgREST needs. Runs inside the postgres
# container: automatically when the data directory is first created, or by hand
# on an existing database. Safe to run more than once.
set -e

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\getenv password POSTGREST_DB_PASSWORD

BEGIN;

-- Only objects in this schema are exposed by the API.
CREATE SCHEMA IF NOT EXISTS api;

-- web_anon: used for requests without a token. Read-only.
SELECT 'CREATE ROLE web_anon NOLOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'web_anon') \gexec

-- authenticator: the role PostgREST logs in as before switching to web_anon.
SELECT 'CREATE ROLE authenticator NOINHERIT LOGIN'
WHERE NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'authenticator') \gexec
ALTER ROLE authenticator PASSWORD :'password';
GRANT web_anon TO authenticator;

GRANT USAGE ON SCHEMA api TO web_anon;
GRANT SELECT ON ALL TABLES IN SCHEMA api TO web_anon;
-- Also covers tables this user creates in the schema later.
ALTER DEFAULT PRIVILEGES IN SCHEMA api GRANT SELECT ON TABLES TO web_anon;

-- Tell PostgREST to reload its schema cache after every schema change.
CREATE OR REPLACE FUNCTION public.pgrst_watch() RETURNS event_trigger
LANGUAGE plpgsql AS $$
BEGIN
  NOTIFY pgrst, 'reload schema';
END;
$$;
DROP EVENT TRIGGER IF EXISTS pgrst_watch;
CREATE EVENT TRIGGER pgrst_watch ON ddl_command_end
  EXECUTE FUNCTION public.pgrst_watch();

COMMIT;
SQL
