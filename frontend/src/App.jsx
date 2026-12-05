import { useEffect, useState } from 'react'
import { Link, NavLink, Route, Routes, useLocation } from 'react-router-dom'
import { LANGUAGES, useI18n } from './i18n/index.jsx'
import Analytics from './pages/Analytics.jsx'
import Chat from './pages/Chat.jsx'
import Login from './pages/Login.jsx'
import Model from './pages/Model.jsx'
import PatientDetail from './pages/PatientDetail.jsx'
import Patients from './pages/Patients.jsx'
import Privacy from './pages/Privacy.jsx'
import Pipeline from './pages/Pipeline.jsx'
import useReadAloud from './useReadAloud.js'

const LINKS = [
  ['/', 'Patients'],
  ['/pipeline', 'Case board'],
  ['/analytics', 'Insights'],
  ['/chat', 'Donor help'],
  ['/model', 'Model report'],
]

function readSetting(key) {
  try { return localStorage.getItem(key) === '1' } catch { return false }
}

// A setting that is on or off, saved in the browser, shown as a class on <html>.
function useSetting(key, className) {
  const [on, setOn] = useState(() => readSetting(key))
  useEffect(() => {
    document.documentElement.classList.toggle(className, on)
    try { localStorage.setItem(key, on ? '1' : '0') } catch { /* private window */ }
  }, [key, className, on])
  return [on, () => setOn(!on)]
}

// Who is signed in (demo only). Kept until the browser tab is closed.
function readSession() {
  try { return JSON.parse(sessionStorage.getItem('session')) } catch { return null }
}

// The same look for all three accessibility buttons; amber ring when switched on.
const toggleClass = (on) =>
  `rounded-lg border border-line px-4 py-2 font-semibold hover:bg-canvas ${on ? 'bg-action-soft ring-2 ring-[#f0a500]' : ''}`
const HEADER_BUTTON = 'min-h-10 rounded-lg border border-white/25 px-4 font-medium hover:bg-white/10'

export default function App() {
  const { t, lang, setLang } = useI18n()
  const [large, toggleLarge] = useSetting('largeText', 'large-text')
  const [contrast, toggleContrast] = useSetting('highContrast', 'high-contrast')
  const [dark, toggleDark] = useSetting('darkMode', 'dark')
  const { pathname } = useLocation()
  const [session, setSession] = useState(readSession)
  const signIn = (next) => {
    setSession(next)
    try {
      if (next) sessionStorage.setItem('session', JSON.stringify(next))
      else sessionStorage.removeItem('session')
    } catch { /* private window */ }
  }

  useEffect(() => { window.scrollTo(0, 0) }, [pathname])
  const reader = useReadAloud(lang, session ? pathname : 'login')

  return (
    <div className="min-h-screen">
      <a href="#content" className="sr-only focus:not-sr-only focus:absolute focus:z-20 focus:bg-white focus:p-3">
        {t('Skip to content')}
      </a>

      <header className="sticky top-0 z-10 border-b border-white/10 bg-navy text-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 px-4 sm:px-8 lg:px-0">
          <div className="flex min-h-16 items-center gap-3">
            {/* Mark: one pair of alleles */}
            <span aria-hidden="true" className="flex gap-1">
              <span className="h-7 w-2.5 rounded-full bg-white" />
              <span className="h-7 w-2.5 rounded-full bg-[#7f95ff]" />
            </span>
            <span className="display text-xl">AllowGuide</span>
          </div>
          {session && <nav aria-label="Main" className="order-last flex w-full gap-7 overflow-x-auto lg:order-none lg:w-auto">
            {LINKS.map(([to, label]) => (
              <NavLink key={to} to={to} end={to === '/'}
                className={({ isActive }) =>
                  `whitespace-nowrap border-b-2 py-5 font-medium ${isActive ? 'border-white text-white' : 'border-transparent text-white/65 hover:text-white'}`}>
                {t(label)}
              </NavLink>
            ))}
          </nav>}
          <div className="flex gap-2">
            <button type="button" popoverTarget="settings" className={HEADER_BUTTON}>{t('Settings')}</button>
            {session && (
              <button type="button" onClick={() => signIn(null)} className={HEADER_BUTTON}
                title={`${session.hospital}, ${session.staffId}`}>
                {t('Sign out')}
              </button>
            )}
          </div>
        </div>
      </header>

      <div id="settings" popover="auto" className="rounded-2xl border border-line bg-white p-5 text-ink shadow-2xl">
        <label className="mb-4 flex items-center justify-between gap-3 font-semibold">
          <span>{t('Language')}</span>
          <select value={lang} onChange={(e) => setLang(e.target.value)}
            className="min-h-10 rounded-lg border border-line bg-white px-3">
            {LANGUAGES.map(([code, label]) => <option key={code} value={code} lang={code}>{label}</option>)}
          </select>
        </label>
        <div className="flex flex-wrap gap-2">
          <button type="button" aria-pressed={dark} onClick={toggleDark} className={toggleClass(dark)}>
            {t('Dark mode')}
          </button>
          <button type="button" aria-pressed={large} onClick={toggleLarge} className={toggleClass(large)}>
            {t('Larger text')}
          </button>
          <button type="button" aria-pressed={contrast} onClick={toggleContrast} className={toggleClass(contrast)}>
            {t('High contrast')}
          </button>
          <button type="button" aria-pressed={reader.speaking} onClick={reader.toggle} className={toggleClass(reader.speaking)}>
            🔊 {t('Read aloud')}
          </button>
          <p role="status" className="w-full empty:hidden">
            {reader.unavailable && t('Voice not available for this language.')}
          </p>
        </div>
      </div>

      <main id="content" className="overflow-x-clip px-4 pb-12 sm:px-8">
        <div className="mx-auto max-w-6xl">
          {!session && pathname !== '/privacy' ? <Login onSignIn={signIn} /> : <Routes>
            <Route path="/privacy" element={<Privacy />} />
            <Route path="/" element={<Patients />} />
            <Route path="/patients/:patientId" element={<PatientDetail />} />
            <Route path="/pipeline" element={<Pipeline />} />
            <Route path="/analytics" element={<Analytics />} />
            <Route path="/chat" element={<Chat />} />
            <Route path="/model" element={<Model />} />
            <Route path="*" element={<p>{t('Page not found. Choose a page from the menu.')}</p>} />
          </Routes>}
        </div>
      </main>
      <footer className="px-4 pb-6 text-center text-sm text-muted">
        {t('Synthetic demo data, no real people. Doctors make the final decision.')}{' '}
        <Link to="/privacy" className="underline">{t('Privacy and consent')}</Link>
      </footer>
    </div>
  )
}
