// Helpers for talking to PostgREST through the /api proxy.

export const OPERATORS = [
  ['eq', 'equals'],
  ['neq', 'not equal'],
  ['gt', 'greater than'],
  ['gte', 'at least'],
  ['lt', 'less than'],
  ['lte', 'at most'],
  ['like', 'like (* wildcard)'],
  ['ilike', 'ilike (* wildcard)'],
  ['in', 'in (a,b,c)'],
  ['is', 'is (null, true, false)'],
]

// Encode a value but keep the punctuation PostgREST uses readable.
const encode = (value) =>
  encodeURIComponent(value).replace(/%2C/g, ',').replace(/%3A/g, ':')

const quoteColumn = (name) =>
  /^[A-Za-z_]\w*$/.test(name) ? name : `"${name.replace(/(["\\])/g, '\\$1')}"`

const encodePath = (path) => path.split('/').map(encodeURIComponent).join('/')

export async function loadSchema() {
  const response = await fetch('/api/')
  if (!response.ok) {
    throw new Error(`PostgREST is not ready (HTTP ${response.status}).`)
  }
  const spec = await response.json()

  const endpoints = Object.entries(spec.paths ?? {})
    .filter(([path]) => path !== '/')
    .map(([path, operations]) => {
      const isFunction = path.startsWith('/rpc/')
      const name = path.replace(/^\/(rpc\/)?/, '')
      if (isFunction) {
        const args = operations.post?.parameters?.find((p) => p.in === 'body')
        return { path, name, isFunction, columns: toColumns(args?.schema) }
      }
      return { path, name, isFunction, columns: toColumns(spec.definitions?.[name]) }
    })
    .sort((a, b) => a.name.localeCompare(b.name))

  const basePath = (spec.basePath ?? '/').replace(/\/$/, '')
  const publicUrl = spec.host
    ? `${spec.schemes?.[0] ?? 'http'}://${spec.host}${basePath}`
    : `${window.location.origin}/api`

  return { endpoints, publicUrl }
}

function toColumns(schema) {
  return Object.entries(schema?.properties ?? {}).map(([name, property]) => ({
    name,
    type: property.type,
    format: property.format ?? property.type ?? '',
    isKey: property.description?.includes('<pk') ?? false,
    required: schema.required?.includes(name) ?? false,
  }))
}

// A starting point for the JSON body, based on the columns that need a value.
export function exampleBody(endpoint) {
  const columns = endpoint.columns.filter(
    (c) => c.required && !(c.isKey && c.type === 'integer'),
  )
  const values = { integer: 0, number: 0, boolean: false, array: [] }
  return JSON.stringify(
    Object.fromEntries(columns.map((c) => [c.name, values[c.type] ?? ''])),
    null,
    2,
  )
}

export function buildRequest(endpoint, form) {
  const { method } = form
  const params = []
  const headers = {}
  const add = (key, value) => params.push(`${encode(key)}=${encode(value)}`)

  if (!endpoint.isFunction) {
    if (method !== 'POST') {
      for (const { column, operator, value } of form.filters) {
        const operand =
          operator === 'in' && !value.startsWith('(') ? `(${value})` : value
        add(column, `${operator}.${operand}`)
      }
    }
    if (method === 'GET') {
      if (form.select.length) add('select', form.select.map(quoteColumn).join(','))
      if (form.orderBy) add('order', `${quoteColumn(form.orderBy)}.${form.direction}`)
      if (form.limit !== '') add('limit', form.limit)
      if (form.offset !== '') add('offset', form.offset)
      if (form.count) headers.Prefer = 'count=exact'
    } else {
      headers.Prefer = 'return=representation'
    }
  }

  const hasBody = method === 'POST' || method === 'PATCH'
  if (hasBody) headers['Content-Type'] = 'application/json'

  const query = params.length ? `?${params.join('&')}` : ''
  return {
    method,
    path: encodePath(endpoint.path) + query,
    headers,
    body: hasBody ? form.body : undefined,
  }
}

export function toCurl(request, publicUrl) {
  const quote = (text) => `'${text.replaceAll("'", `'\\''`)}'`
  const parts = [`curl ${quote(publicUrl + request.path)}`]
  if (request.method !== 'GET') parts.push(`-X ${request.method}`)
  for (const [name, value] of Object.entries(request.headers)) {
    parts.push(`-H ${quote(`${name}: ${value}`)}`)
  }
  if (request.body !== undefined) parts.push(`-d ${quote(request.body)}`)
  return parts.join(' \\\n  ')
}

export async function send({ method, path, headers, body }) {
  const started = performance.now()
  const response = await fetch(`/api${path}`, { method, headers, body })
  const text = await response.text()
  let data
  try {
    data = JSON.parse(text)
  } catch {
    data = undefined
  }
  return {
    ok: response.ok,
    status: response.status,
    statusText: response.statusText,
    duration: Math.round(performance.now() - started),
    range: response.headers.get('Content-Range'),
    text,
    data,
  }
}
