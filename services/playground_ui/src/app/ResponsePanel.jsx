import { useState } from 'react'

const PRIVILEGES = { GET: 'SELECT', POST: 'INSERT', PATCH: 'UPDATE', DELETE: 'DELETE' }

const isRow = (value) =>
  value !== null && typeof value === 'object' && !Array.isArray(value)

const formatCell = (value) =>
  typeof value === 'object' ? JSON.stringify(value) : String(value)

const quoteIdentifier = (name) =>
  /^[a-z_][a-z0-9_]*$/.test(name) ? name : `"${name.replaceAll('"', '""')}"`

export default function ResponsePanel({ response, endpoint }) {
  const [view, setView] = useState('table')
  const { ok, status, statusText, duration, range, text, data, method } = response

  const rows = ok && Array.isArray(data) && data.every(isRow) ? data : null
  const headings = rows ? [...new Set(rows.flatMap(Object.keys))] : []
  const pretty = data === undefined ? text : JSON.stringify(data, null, 2)
  const total = range?.split('/')[1]
  // 42501 is PostgreSQL's "insufficient privilege" error.
  const denied = data?.code === '42501' && !endpoint.isFunction

  return (
    <section className="response" aria-live="polite">
      <div className="row spread">
        <div className="row">
          <h2>Response</h2>
          <span className={ok ? 'status good' : 'status bad'}>
            {status} {statusText}
          </span>
          <span>{duration} ms</span>
          {rows && (
            <span>
              {rows.length} {rows.length === 1 ? 'row' : 'rows'}
              {total && total !== '*' && method === 'GET' && ` of ${total}`}
            </span>
          )}
        </div>
        {rows && (
          <div className="row" role="group" aria-label="Response view">
            {['table', 'json'].map((name) => (
              <button
                key={name}
                type="button"
                aria-pressed={view === name}
                onClick={() => setView(name)}
              >
                {name === 'table' ? 'Table' : 'JSON'}
              </button>
            ))}
          </div>
        )}
      </div>

      {denied && (
        <div className="notice">
          Anonymous requests may not be allowed to do this. To allow it, run this SQL as
          the database owner:
          <pre>
            GRANT {PRIVILEGES[method]} ON api.{quoteIdentifier(endpoint.name)} TO web_anon;
          </pre>
        </div>
      )}

      {rows && view === 'table' ? (
        rows.length === 0 ? (
          <p>No rows returned.</p>
        ) : (
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  {headings.map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={index}>
                    {headings.map((h) => (
                      <td key={h}>
                        {row[h] === null ? <small>null</small> : formatCell(row[h])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : (
        <pre>{pretty || 'Empty response'}</pre>
      )}
    </section>
  )
}
