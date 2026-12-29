import { useEffect, useRef, useState } from 'react'
import ResponsePanel from './ResponsePanel.jsx'
import { OPERATORS, buildRequest, exampleBody, send, toCurl } from './postgrest.js'

const METHODS = [
  ['GET', 'Read'],
  ['POST', 'Insert'],
  ['PATCH', 'Update'],
  ['DELETE', 'Delete'],
]

export default function RequestPanel({ endpoint, publicUrl }) {
  const { columns, isFunction } = endpoint
  const [form, setForm] = useState(() => ({
    method: isFunction ? 'POST' : 'GET',
    select: [],
    filters: [],
    orderBy: '',
    direction: 'asc',
    limit: '20',
    offset: '',
    count: false,
    body: exampleBody(endpoint),
  }))
  const [response, setResponse] = useState(null)
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const [copied, setCopied] = useState(false)
  const latest = useRef(0)
  const nextFilterId = useRef(0)

  const set = (changes) => {
    setForm((current) => ({ ...current, ...changes }))
    setCopied(false)
  }
  const { method } = form
  const request = buildRequest(endpoint, form)
  const curl = toCurl(request, publicUrl)

  async function run() {
    setError('')
    if (request.body !== undefined) {
      try {
        JSON.parse(request.body)
      } catch (cause) {
        setError(`The body is not valid JSON. ${cause.message}`)
        return
      }
    }
    const changesRows = method === 'PATCH' || method === 'DELETE'
    if (
      changesRows &&
      form.filters.length === 0 &&
      !window.confirm(`No filters are set. ${method} every row in ${endpoint.name}?`)
    ) {
      return
    }

    // Ignore replies to anything but the most recent request.
    const id = ++latest.current
    setSending(true)
    try {
      const result = await send(request)
      if (id === latest.current) setResponse({ ...result, method })
    } catch (cause) {
      if (id === latest.current) {
        setResponse(null)
        setError(`The request failed. ${cause.message}`)
      }
    } finally {
      if (id === latest.current) setSending(false)
    }
  }

  // Show some rows straight away. Functions may have side effects, so wait for those.
  useEffect(() => {
    if (!isFunction) run()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const setFilter = (id, changes) =>
    set({ filters: form.filters.map((f) => (f.id === id ? { ...f, ...changes } : f)) })

  const toggleColumn = (name) =>
    set({
      select: form.select.includes(name)
        ? form.select.filter((c) => c !== name)
        : [...form.select, name],
    })

  async function copyCurl() {
    try {
      await navigator.clipboard.writeText(curl)
      setCopied(true)
    } catch {
      setError('The browser blocked copying. Select the command and copy it by hand.')
    }
  }

  return (
    <>
      <h1>{endpoint.name}</h1>
      <form
        onSubmit={(event) => {
          event.preventDefault()
          run()
        }}
      >
        {!isFunction && (
          <div className="methods" role="group" aria-label="Method">
            {METHODS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={method === value}
                onClick={() => set({ method: value })}
              >
                {label} <small>{value}</small>
              </button>
            ))}
          </div>
        )}

        {!isFunction && method === 'GET' && (
          <fieldset>
            <legend>Columns {form.select.length === 0 && <small>all</small>}</legend>
            <div className="row">
              {columns.map((column) => (
                <label key={column.name} className="check">
                  <input
                    type="checkbox"
                    checked={form.select.includes(column.name)}
                    onChange={() => toggleColumn(column.name)}
                  />
                  {column.name} <small>{column.format}</small>
                </label>
              ))}
            </div>
          </fieldset>
        )}

        {!isFunction && method !== 'POST' && (
          <fieldset>
            <legend>Filters</legend>
            {form.filters.map((filter) => (
              <div className="row filter" key={filter.id}>
                <select
                  aria-label="Filter column"
                  value={filter.column}
                  onChange={(e) => setFilter(filter.id, { column: e.target.value })}
                >
                  {columns.map((c) => (
                    <option key={c.name}>{c.name}</option>
                  ))}
                </select>
                <select
                  aria-label="Filter operator"
                  value={filter.operator}
                  onChange={(e) => setFilter(filter.id, { operator: e.target.value })}
                >
                  {OPERATORS.map(([value, label]) => (
                    <option key={value} value={value}>
                      {label}
                    </option>
                  ))}
                </select>
                <input
                  aria-label="Filter value"
                  value={filter.value}
                  onChange={(e) => setFilter(filter.id, { value: e.target.value })}
                />
                <button
                  type="button"
                  onClick={() =>
                    set({ filters: form.filters.filter((f) => f.id !== filter.id) })
                  }
                >
                  Remove
                </button>
              </div>
            ))}
            <button
              type="button"
              disabled={columns.length === 0}
              onClick={() =>
                set({
                  filters: [
                    ...form.filters,
                    {
                      id: nextFilterId.current++,
                      column: columns[0].name,
                      operator: 'eq',
                      value: '',
                    },
                  ],
                })
              }
            >
              Add filter
            </button>
          </fieldset>
        )}

        {!isFunction && method === 'GET' && (
          <div className="row options">
            <label>
              Order by
              <select value={form.orderBy} onChange={(e) => set({ orderBy: e.target.value })}>
                <option value="">None</option>
                {columns.map((c) => (
                  <option key={c.name} value={c.name}>
                    {c.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Direction
              <select
                value={form.direction}
                disabled={!form.orderBy}
                onChange={(e) => set({ direction: e.target.value })}
              >
                <option value="asc">Ascending</option>
                <option value="desc">Descending</option>
              </select>
            </label>
            <label>
              Limit
              <input
                type="number"
                min="0"
                value={form.limit}
                onChange={(e) => set({ limit: e.target.value })}
              />
            </label>
            <label>
              Offset
              <input
                type="number"
                min="0"
                value={form.offset}
                onChange={(e) => set({ offset: e.target.value })}
              />
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={form.count}
                onChange={(e) => set({ count: e.target.checked })}
              />
              Count all matching rows
            </label>
          </div>
        )}

        {request.body !== undefined && (
          <label className="body">
            {isFunction ? 'Arguments (JSON)' : 'Body (JSON)'}
            <textarea
              rows={6}
              spellCheck={false}
              value={form.body}
              onChange={(e) => set({ body: e.target.value })}
            />
          </label>
        )}

        <div className="curl">
          <pre aria-label="Equivalent curl command">{curl}</pre>
          <div className="row">
            <button type="submit" className="primary" disabled={sending}>
              {sending ? 'Sending…' : 'Send request'}
            </button>
            <button type="button" onClick={copyCurl}>
              {copied ? 'Copied' : 'Copy curl'}
            </button>
          </div>
        </div>
      </form>

      {error && (
        <div className="notice bad" role="alert">
          {error}
        </div>
      )}
      {response && <ResponsePanel response={response} endpoint={endpoint} />}
    </>
  )
}
