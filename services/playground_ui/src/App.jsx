import { useEffect, useState } from 'react'
import PostgrestPlayground from './PostgrestPlayground.jsx'

// Add an entry here to add a page to the menu.
const MENU = [
  { hash: '#/postgrest', label: 'PostgREST Playground', Page: PostgrestPlayground },
]

export default function App() {
  const [hash, setHash] = useState(window.location.hash)

  useEffect(() => {
    const onChange = () => setHash(window.location.hash)
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  const current = MENU.find((item) => item.hash === hash) ?? MENU[0]

  return (
    <div className="app">
      <header className="topbar">
        <strong>Playground UI</strong>
        <nav aria-label="Main menu">
          {MENU.map((item) => (
            <a
              key={item.hash}
              href={item.hash}
              aria-current={item === current ? 'page' : undefined}
            >
              {item.label}
            </a>
          ))}
        </nav>
      </header>
      <current.Page />
    </div>
  )
}
