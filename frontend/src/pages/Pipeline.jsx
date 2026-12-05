// Cases as a simple list (default) or a Kanban board. Choosing a case opens its details.
import { useI18n } from '../i18n/index.jsx'
import { useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, useApi } from '../api.js'
import CaseHistory from '../components/CaseHistory.jsx'
import CaseList from '../components/CaseList.jsx'
import Consent from '../components/Consent.jsx'
import Contact from '../components/Contact.jsx'
import { NEXT_LABEL } from '../components/stages.js'
import { Button, Level, PageTitle, Status } from '../components/ui.jsx'

// Stages that book a slot, and the type of center that provides it.
const SLOT_STAGES = { 'Confirmatory Typing': 'HLA Lab', 'Collection Scheduled': 'Apheresis Center' }
const NEEDS_CONSENT = 'Confirmatory Typing' // from this stage on
// Hard to undo, so ask once more.
const FINAL_STAGES = ['Transplanted']
const CLOSE_REASONS = ['Donor declined', 'Donor not reachable', 'Failed confirmatory typing', 'Failed medical workup']

function readView() {
  try { return localStorage.getItem('caseView') === 'board' ? 'board' : 'list' } catch { return 'list' }
}

export default function Pipeline() {
  const { t } = useI18n()
  const { data, error, reload } = useApi('/pipeline')
  // The open case is kept in the address (?case=27) so other pages can link to it.
  const [params, setParams] = useSearchParams()
  const openId = Number(params.get('case'))
  const setOpenId = (id) => setParams(id ? { case: id } : {}, { replace: true })
  const [search, setSearch] = useState('')
  const text = search.trim().toLowerCase()
  const matches = (c) => `${c.patient_name} ${c.donor_name}`.toLowerCase().includes(text)
  const [view, setView] = useState(readView)
  const chooseView = (next) => {
    setView(next)
    try { localStorage.setItem('caseView', next) } catch { /* private window */ }
  }
  const open = data?.cases.filter((c) => c.status !== 'closed' && matches(c)) ?? []
  const selected = data?.cases.find((c) => c.case_id === openId)
  const closed = data?.cases.filter((c) => c.status === 'closed') ?? []

  return (
    <>
      <PageTitle title={t('Case board')}>{t('Open a case to see contact details and move it forward.')}</PageTitle>
      <Status error={error} loading={!data && !error} />
      {data && (
        <>
          <div className="mb-5 flex flex-wrap items-end justify-between gap-3">
          <label className="block w-full max-w-md">
            <span className="mb-1 block font-semibold">{t('Find a case')}</span>
            <input type="search" value={search} onChange={(e) => setSearch(e.target.value)}
              placeholder={t('Patient or donor name')}
              className="min-h-11 w-full rounded-lg border border-line bg-white px-4" />
          </label>
          <div role="group" aria-label={t('Choose a view')} className="flex gap-2">
            {[['list', 'List'], ['board', 'Board']].map(([key, label]) => (
              <Button key={key} kind={view === key ? 'primary' : 'secondary'} aria-pressed={view === key}
                onClick={() => chooseView(key)}>{t(label)}</Button>
            ))}
          </div>
          </div>
          {view === 'list' && <CaseList cases={open} stages={data.stages} onOpen={setOpenId} />}
          {view === 'board' && (
          <div className="grid gap-3 md:grid-cols-3 xl:grid-cols-6">
            {data.stages.map((stage) => {
              const cases = data.cases.filter((c) => c.stage === stage && c.status !== 'closed' && matches(c))
              return (
                <section key={stage} aria-label={t(stage)}>
                  <h2 className="mb-2 flex items-start justify-between gap-2 border-b-3 border-navy pb-2 font-bold xl:min-h-16">
                    {t(stage)}<span className="text-muted">{cases.length}</span>
                  </h2>
                  <ul className="space-y-2">
                    {cases.map((c) => (
                      <li key={c.case_id}>
                        <button type="button" onClick={() => setOpenId(c.case_id)}
                          className="w-full rounded-xl border border-line bg-white p-3 text-left hover:border-action">
                          <span className="block font-bold">{c.patient_name}</span>
                          <span className="block text-sm text-muted">{t('Donor {name}', { name: c.donor_name })}</span>
                          {c.status === 'active' && <span className="mt-1 block text-sm"><Level level={c.urgency_level} /></span>}
                        </button>
                      </li>
                    ))}
                  </ul>
                  {!cases.length && <p className="text-sm text-muted">{t('No cases')}</p>}
                </section>
              )
            })}
          </div>
          )}
          {closed.length > 0 && (
            <details className="mt-6">
              <summary className="font-semibold">{t('Stopped cases ({n})', { n: closed.length })}</summary>
              <ul className="mt-2 space-y-1">
                {closed.map((c) => (
                  <li key={c.case_id}>{t('{patient} with donor {donor}. {reason}, at {stage}.', { patient: c.patient_name, donor: c.donor_name, reason: t(c.close_reason), stage: t(c.stage) })}</li>
                ))}
              </ul>
            </details>
          )}
        </>
      )}
      {selected && (
        <CaseDrawer key={selected.case_id} item={selected} stages={data.stages}
          onChange={reload} onClose={() => setOpenId(null)} />
      )}
    </>
  )
}

function CaseDrawer({ item: c, stages, onChange, onClose }) {
  const { t, lang } = useI18n()
  const dialog = useRef(null)
  const [mode, setMode] = useState(null) // null, 'center', 'close', 'consent', 'confirm' or 'withdraw'
  const [centers, setCenters] = useState([])
  const [centerId, setCenterId] = useState('')
  const [reason, setReason] = useState(CLOSE_REASONS[0])
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const step = stages.indexOf(c.stage)
  const next = stages[step + 1]
  const needsConsent = c.consent !== 'given' && step + 1 >= stages.indexOf(NEEDS_CONSENT)

  // showModal gives keyboard focus trapping and closing with Escape.
  useEffect(() => { if (!dialog.current.open) dialog.current.showModal() }, [])

  async function run(action) {
    setBusy(true)
    setError(null)
    try {
      await action()
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  const send = (path, body) => run(async () => {
    await api(`/pipeline/${c.case_id}/${path}`, body)
    setMode(null)
    onChange()
  })

  // Stages with a slot first show the nearest centers with room.
  function moveNext() {
    const type = SLOT_STAGES[next]
    if (FINAL_STAGES.includes(next)) return setMode('confirm')
    if (!type) return send('advance', {})
    return run(async () => {
      const options = (await api(`/pipeline/${c.case_id}/suggestions`))[type]
      if (!options.length) throw new Error(t('No {type} has a free slot.', { type: t(type) }))
      setCenters(options)
      setCenterId(options[0].center_id)
      setMode('center')
    })
  }

  const select = 'mt-1 min-h-11 w-full rounded-md border border-line bg-white px-2'

  return (
    <dialog ref={dialog} className="drawer p-6" aria-labelledby="case-title" onClose={onClose}>
      <div className="flex items-start justify-between gap-3">
        <h2 id="case-title" className="text-2xl font-bold">{c.patient_name}</h2>
        <Button kind="secondary" onClick={() => dialog.current.close()}>{t('Close panel')}</Button>
      </div>
      <p className="mt-1">{t('Donor {name} from {city}. HLA match {score} of 10.', { name: c.donor_name, city: t(c.donor_city), score: c.hla_score })}</p>
      <Link to={`/patients/${c.patient_id}`} className="font-semibold text-action underline">{t('Open patient record')}</Link>

      <ol className="my-5 space-y-1" aria-label={t('Progress')}>
        {stages.map((s, i) => (
          <li key={s} aria-current={i === step ? 'step' : undefined}
            className={`border-l-4 pl-3 ${i < step ? 'border-match text-muted' : i === step ? 'border-action font-bold' : 'border-line text-muted'}`}>
            {t(s)}{i < step && ` ${t('(done)')}`}{i === step && ` ${t('(current)')}`}
          </li>
        ))}
      </ol>

      {c.lab_name && <p>{t('HLA lab: {name}', { name: c.lab_name })}</p>}
      {c.apheresis_name && <p>{t('Collection center: {name}', { name: c.apheresis_name })}</p>}
      {c.status === 'closed' && <p className="font-semibold">{t('Case stopped: {reason}', { reason: t(c.close_reason) })}</p>}
      <div className="mt-3"><Contact contact={c.donor_contact} /></div>

      {c.status === 'active' && mode === null && (
        <div className="mt-5 flex flex-col gap-2">
          {needsConsent
            ? <Button disabled={busy} onClick={() => setMode('consent')}>{t('Ask for consent with the donor')}</Button>
            : <Button disabled={busy} onClick={moveNext}>{t(NEXT_LABEL[next])}</Button>}
          {c.consent === 'given' && <Button kind="secondary" disabled={busy} onClick={() => setMode('withdraw')}>{t('Donor withdraws consent')}</Button>}
          <Button kind="danger" disabled={busy} onClick={() => setMode('close')}>{t('Stop this case')}</Button>
        </div>
      )}

      {c.consent && <p className="mt-3 font-semibold">{t(`Consent ${c.consent}`)}</p>}

      {c.status === 'active' && mode === 'consent' && (
        <Consent donorName={c.donor_name} busy={busy} onCancel={() => setMode(null)}
          onDecide={(decision, language) => send('consent', { decision, language })} />
      )}

      {c.status === 'active' && (mode === 'confirm' || mode === 'withdraw') && (
        <div role="alert" className="mt-5 space-y-3 rounded-lg border border-line p-4">
          <p className="font-semibold">{t(mode === 'confirm'
            ? 'Please confirm: mark this patient as transplanted? This cannot be undone and stops other cases for this patient.'
            : 'Please confirm: the donor withdraws consent? The case stops and cannot be reopened.')}</p>
          <Button kind={mode === 'withdraw' ? 'danger' : 'primary'} disabled={busy}
            onClick={() => (mode === 'confirm' ? send('advance', {}) : send('consent', { decision: 'withdrawn', language: lang }))}>
            {t('Confirm')}
          </Button>{' '}
          <Button kind="secondary" onClick={() => setMode(null)}>{t('Cancel')}</Button>
        </div>
      )}

      {c.status === 'active' && mode === 'center' && (
        <div className="mt-5 space-y-3">
          <label className="block font-semibold">
            {t('{type}, nearest to the donor first', { type: t(SLOT_STAGES[next]) })}
            <select value={centerId} onChange={(e) => setCenterId(e.target.value)} className={select}>
              {centers.map((o) => (
                <option key={o.center_id} value={o.center_id}>{t('{name}, {km} km, {free} free', { name: o.name, km: o.distance_km, free: o.free_slots })}</option>
              ))}
            </select>
          </label>
          <Button disabled={busy} onClick={() => send('advance', { center_id: centerId })}>{t('Book this slot')}</Button>{' '}
          <Button kind="secondary" onClick={() => setMode(null)}>{t('Cancel')}</Button>
        </div>
      )}

      {c.status === 'active' && mode === 'close' && (
        <div className="mt-5 space-y-3">
          <label className="block font-semibold">
            {t('Why is this case stopping?')}
            <select value={reason} onChange={(e) => setReason(e.target.value)} className={select}>
              {CLOSE_REASONS.map((r) => <option key={r} value={r}>{t(r)}</option>)}
            </select>
          </label>
          <Button kind="danger" disabled={busy} onClick={() => send('close', { reason })}>{t('Stop case')}</Button>{' '}
          <Button kind="secondary" onClick={() => setMode(null)}>{t('Keep case open')}</Button>
        </div>
      )}
      {error && <div className="mt-3"><Status error={error} /></div>}
      <CaseHistory key={c.updated_at + c.consent} caseId={c.case_id} />
    </dialog>
  )
}
