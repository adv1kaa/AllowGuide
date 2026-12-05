import { useI18n } from '../i18n/index.jsx'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { useApi } from '../api.js'
import { Level, PageTitle, Panel, Status, Tabs } from '../components/ui.jsx'

const PAGE = 12
const COLUMNS = 'gap-x-8 md:grid-cols-[1.1fr_1.6fr_11rem_8rem]'
const BARS = { Critical: 'bg-alert', High: 'bg-miss', Medium: 'bg-yellow-500', Low: 'bg-slate-400' }

export default function Patients() {
  const { t } = useI18n()
  const { data, error } = useApi('/patients')
  const [search, setSearch] = useState('')
  const [level, setLevel] = useState('All')
  const [count, setCount] = useState(PAGE)

  const all = data ?? []
  const text = search.trim().toLowerCase()
  const found = all.filter((p) =>
    (level === 'All' || p.triage.level === level) &&
    `${p.patient_id} ${p.name} ${p.diagnosis} ${p.hospital_city} ${t(p.diagnosis)} ${t(p.hospital_city)}`.toLowerCase().includes(text))
  const tabs = ['All', 'Critical', 'High', 'Medium', 'Low'].map((l) =>
    [l, `${t(l)} (${l === 'All' ? all.length : all.filter((p) => p.triage.level === l).length})`])

  return (
    <>
      <PageTitle title={t('Patients waiting for a donor')}>
        {t('The most urgent patient is first. Choose a patient to see matching donors.')}
      </PageTitle>
      <Status error={error} loading={!data && !error} />
      {data && (
        <>
          <label className="mb-4 block max-w-md">
            <span className="mb-1 block font-semibold">{t('Find a patient')}</span>
            <input type="search" value={search}
              onChange={(e) => { setSearch(e.target.value); setCount(PAGE) }}
              placeholder={t('Name, ID, diagnosis or city')}
              className="min-h-11 w-full rounded-lg border border-line bg-white px-4 shadow-sheet" />
          </label>
          <Tabs label={t('Filter by urgency')} options={tabs} value={level}
            onChange={(l) => { setLevel(l); setCount(PAGE) }} />

          <Panel className="mt-5 overflow-hidden">
            <div aria-hidden="true" className={`hidden border-b border-line bg-canvas/60 px-6 py-3 text-sm text-muted md:grid ${COLUMNS}`}>
              <span>{t('Patient')}</span><span>{t('Diagnosis')}</span><span>{t('Urgency')}</span><span />
            </div>
            <ul className="divide-y divide-line">
              {found.slice(0, count).map((p) => (
                <li key={p.patient_id}>
                  <Link to={`/patients/${p.patient_id}`}
                    className={`group grid gap-y-3 px-6 py-5 hover:bg-action-soft md:items-center ${COLUMNS}`}>
                    <div>
                      <div className="display text-xl">{p.name}</div>
                      <div className="text-sm text-muted">{t(p.sex === 'M' ? '{age} years, male' : '{age} years, female', { age: p.age })}</div>
                    </div>
                    <div>
                      <div>{t(p.diagnosis)}</div>
                      <div className="text-sm text-muted">{t(p.hospital_city)}. {t('Waiting {days} days', { days: p.triage.days_waiting })}</div>
                    </div>
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <Level level={p.triage.level} />
                        <span className="display text-2xl">{Math.round(p.triage.score)}</span>
                      </div>
                      <div aria-hidden="true" className="mt-2 h-1 rounded-full bg-line">
                        <div className={`h-1 rounded-full ${BARS[p.triage.level]}`} style={{ width: `${p.triage.score}%` }} />
                      </div>
                    </div>
                    <div className="font-semibold text-action group-hover:underline md:text-right">{t('View donors')}</div>
                  </Link>
                </li>
              ))}
              {!found.length && <li className="p-6 text-muted">{t('No patient matches. Clear the search or choose All.')}</li>}
            </ul>
          </Panel>
          {found.length > count && (
            <button type="button" onClick={() => setCount(count + PAGE)}
              className="mt-4 min-h-11 rounded-lg border border-line bg-white px-5 font-semibold">
              {t('Show more patients ({n} left)', { n: found.length - count })}
            </button>
          )}
        </>
      )}
    </>
  )
}
