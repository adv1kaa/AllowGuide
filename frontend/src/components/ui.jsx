import { useI18n } from '../i18n/index.jsx'

// Small shared building blocks.

export function Panel({ className = '', children }) {
  return <div className={`rounded-2xl border border-line bg-white shadow-sheet ${className}`}>{children}</div>
}

/** Page heading on the dark band. `above` and `below` add content to the same band. */
export function PageTitle({ title, children, above, below }) {
  return (
    <div className="band mb-8 pt-8 pb-9">
      {above}
      <h1 className="text-4xl font-semibold sm:text-5xl">{title}</h1>
      {children && <p className="mt-3 max-w-2xl text-muted">{children}</p>}
      {below}
    </div>
  )
}

export function Status({ error, loading }) {
  const { t } = useI18n()
  if (error) return <p role="alert" className="rounded-md border border-alert/30 bg-red-50 p-3 text-alert">{error}</p>
  if (loading) return <p role="status" className="py-8 text-muted">{t('Loading…')}</p>
  return null
}

// The word carries the meaning; the dot color only helps scanning.
const TINTS = { Critical: 'bg-red-100', High: 'bg-orange-100', Medium: 'bg-yellow-100', Low: 'bg-slate-100' }
const DOTS = { Critical: 'bg-alert', High: 'bg-miss', Medium: 'bg-yellow-500', Low: 'bg-slate-400' }

export function Level({ level }) {
  const { t } = useI18n()
  return (
    <span className={`inline-flex w-fit items-center gap-2 rounded-md px-2.5 py-1 text-sm font-semibold text-ink ${TINTS[level]}`}>
      <span aria-hidden="true" className={`h-2.5 w-2.5 rounded-full ${DOTS[level]}`} />
      {t(level)}
    </span>
  )
}

const BUTTONS = {
  primary: 'bg-action text-white hover:bg-action-dark',
  secondary: 'border border-line bg-white text-ink hover:bg-canvas',
  danger: 'border border-alert/40 bg-white text-alert hover:bg-red-50',
}

export function Button({ kind = 'primary', className = '', ...props }) {
  return (
    <button type="button"
      className={`min-h-11 rounded-lg px-5 py-2 font-semibold disabled:cursor-not-allowed disabled:opacity-50 ${BUTTONS[kind]} ${className}`}
      {...props} />
  )
}

/** A row of choices where one is selected. */
export function Tabs({ label, options, value, onChange }) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-x-6 border-b border-line">
      {options.map(([key, text]) => (
        <button key={key} type="button" aria-pressed={value === key} onClick={() => onChange(key)}
          className={`-mb-px min-h-11 border-b-2 font-semibold ${
            value === key ? 'border-action text-ink' : 'border-transparent text-muted hover:text-ink'}`}>
          {text}
        </button>
      ))}
    </div>
  )
}

/** A few headline numbers on one sheet, divided by hairlines. */
export function Figures({ items }) {
  return (
    <Panel className="overflow-hidden">
      <dl className="grid grid-cols-2 gap-px bg-line md:grid-cols-4">
        {items.map(([label, value, note]) => (
          <div key={label} className="bg-white p-6">
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="display mt-2 text-4xl">{value}</dd>
            {note && <dd className="mt-1 text-sm text-muted">{note}</dd>}
          </div>
        ))}
      </dl>
    </Panel>
  )
}
