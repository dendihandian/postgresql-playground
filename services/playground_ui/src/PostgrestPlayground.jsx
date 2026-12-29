import { useCallback, useEffect, useState } from 'react'
import RequestPanel from './RequestPanel.jsx'
import { loadSchema } from './postgrest.js'

const EXAMPLE_SQL = `CREATE TABLE api.todos (
  id   int GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  task text NOT NULL
);
INSERT INTO api.todos (task) VALUES ('Try PostgREST');`

export default function PostgrestPlayground() {
  const [schema, setSchema] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [selected, setSelected] = useState('')

  const refresh = useCallback(async () => {
    setLoading(true)
    try {
      setSchema(await loadSchema())
      setError('')
    } catch (cause) {
      setError(cause.message)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refresh()
  }, [refresh])

  const endpoints = schema?.endpoints ?? []
  const endpoint =
    endpoints.find((e) => e.path === selected) ??
    endpoints.find((e) => !e.isFunction) ??
    endpoints[0]
  const groups = [
    ['Tables and views', endpoints.filter((e) => !e.isFunction)],
    ['Functions', endpoints.filter((e) => e.isFunction)],
  ]

  return (
    <div className="playground">
      <aside>
        <div className="row spread">
          <h2>Endpoints</h2>
          <button type="button" onClick={refresh} disabled={loading}>
            {loading ? 'Loading…' : 'Refresh'}
          </button>
        </div>
        {groups.map(
          ([title, items]) =>
            items.length > 0 && (
              <section key={title}>
                <h3>{title}</h3>
                <ul>
                  {items.map((item) => (
                    <li key={item.path}>
                      <button
                        type="button"
                        className="endpoint"
                        aria-pressed={item === endpoint}
                        onClick={() => setSelected(item.path)}
                      >
                        {item.name}
                      </button>
                    </li>
                  ))}
                </ul>
              </section>
            ),
        )}
      </aside>

      <main>
        {error && (
          <div className="notice bad" role="alert">
            <strong>Could not load the API.</strong> {error} Check that the{' '}
            <code>postgrest</code> service is running and its database setup script has
            been run, then select Refresh.
          </div>
        )}
        {!error && schema && !endpoint && (
          <div className="notice">
            <strong>The api schema is empty.</strong>
            <p>Create a table in pgweb or psql, then select Refresh. For example:</p>
            <pre>{EXAMPLE_SQL}</pre>
          </div>
        )}
        {!error && endpoint && (
          <RequestPanel
            // Start with a clean form when the endpoint or its columns change.
            key={endpoint.path + endpoint.columns.map((c) => c.name).join()}
            endpoint={endpoint}
            publicUrl={schema.publicUrl}
          />
        )}
      </main>
    </div>
  )
}
