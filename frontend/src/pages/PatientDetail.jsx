import { useI18n } from '../i18n/index.jsx'
import { explanation } from '../i18n/explain.js'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api, percent, useApi } from '../api.js'
import Contact from '../components/Contact.jsx'
import { Button, Level, PageTitle, Panel, Status } from '../components/ui.jsx'

const PAGE = 4

export default function PatientDetail() {
  const { t } = useI18n()
  const { patientId } = useParams()
  const patient = useApi(`/patients/${patientId}`)
  const ranking = useApi(`/patients/${patientId}/donors`)
  const [message, setMessage] = useState(null)
  const [showAll, setShowAll] = useState(false)

  const p = patient.data
  const result = ranking.data
  const transplanted = p?.status === 'Transplanted'
  // Keep donors with a started case visible even if they rank low.
  const donors = result?.donors.filter((d) => showAll || d.rank <= PAGE || d.case_id) ?? []
  const hidden = (result?.donors.length ?? 0) - donors.length

  async function initiate(donor) {
    setMessage(null)
    try {
      await api('/pipeline', {
        patient_id: patientId,
        donor_id: donor.donor_id,
        acknowledge_below_threshold: result.below_threshold,
      })
    } catch (e) {
      setMessage(e.message)
    }
    ranking.reload()
    patient.reload()
  }

  return (
    <>
      <Status error={patient.error} loading={!p && !patient.error} />
      {p && (
        <>
          <PageTitle title={p.name}
            above={<Link to="/" className="mb-5 inline-block text-sm text-muted hover:underline">← {t('Back to all patients')}</Link>}
            below={<HlaProfile patient={p} transplanted={transplanted} />}>
            {t(p.sex === 'M' ? '{diagnosis}, {stage}. {age}-year-old male in {city}.' : '{diagnosis}, {stage}. {age}-year-old female in {city}.',
              { diagnosis: t(p.diagnosis), stage: t(p.disease_stage), age: p.age, city: t(p.hospital_city) })}
            {' '}{t('Patient ID')}: {p.patient_id}
          </PageTitle>
          {!transplanted && (
            <details className="-mt-4 mb-8 text-sm">
              <summary className="text-muted">{t('How urgency was scored: {score} out of 100', { score: p.triage.score })}</summary>
              <p className="mt-1">
                {t('Points for stated urgency: {urgency}. Diagnosis: {diagnosis}. Disease stage: {stage}. Waiting {days} days: {waiting}.', {
                  urgency: p.triage.breakdown.urgency, diagnosis: p.triage.breakdown.diagnosis,
                  stage: p.triage.breakdown.disease_stage, days: p.triage.days_waiting, waiting: p.triage.breakdown.days_waiting,
                })}
              </p>
            </details>
          )}
        </>
      )}

      <h2 className="text-2xl font-semibold">{t('Suggested donors')}</h2>
      <p className="mb-4 text-muted">{t('Best HLA match first. Donors with an equal match are ordered by overall score.')}</p>
      {message && <div className="mb-3"><Status error={message} /></div>}
      <Status error={ranking.error} loading={!result && !ranking.error} />
      {result?.warning && (
        <p role="alert" className="mb-4 rounded-lg border-l-4 border-miss bg-orange-50 p-4 font-semibold">
          {t('No donor reaches {threshold}/10. Showing the closest matches ({best}/10). Specialist review required.',
            { threshold: result.threshold, best: result.donors[0]?.hla.score })}
        </p>
      )}
      {result && !result.donors.length && <p className="text-muted">{t('No donor is available for this patient.')}</p>}
      <ol className="space-y-3">
        {donors.map((d) => (
          <li key={d.donor_id}>
            <Donor donor={d} needsConfirm={result.below_threshold} transplanted={transplanted} onInitiate={initiate} />
          </li>
        ))}
      </ol>
      {hidden > 0 && (
        <Button kind="secondary" className="mt-4" onClick={() => setShowAll(true)}>{t('Show {n} more donors', { n: hidden })}</Button>
      )}
    </>
  )
}

const LOCI = ['A', 'B', 'C', 'DRB1', 'DQB1']
const short = (allele) => allele.split('*')[1] ?? allele

/** The patient's key facts and the ten alleles every donor is compared with. */
function HlaProfile({ patient: p, transplanted }) {
  const { t } = useI18n()
  const facts = [
    [t('Urgency'), transplanted ? t('Transplanted') : <><span>{Math.round(p.triage.score)}</span> <Level level={p.triage.level} /></>],
    [t('Blood group'), p.blood_group],
    [t('CMV'), t(p.cmv_status)],
    [t('Weight'), `${p.weight_kg} kg`],
  ]
  return (
    <div className="mt-8 grid gap-8 border-t border-white/15 pt-6 lg:grid-cols-[1fr_1.1fr]">
      <dl className="flex flex-wrap gap-x-10 gap-y-4">
        {facts.map(([label, value]) => (
          <div key={label}>
            <dt className="text-sm text-muted">{label}</dt>
            <dd className="display mt-1 flex items-center gap-2 text-3xl">{value}</dd>
          </div>
        ))}
      </dl>
      <div>
        <div className="mb-2 text-sm text-muted">{t('Patient alleles')}</div>
        <div className="grid grid-cols-5 gap-2">
          {LOCI.map((locus) => (
            <div key={locus} className="text-center">
              {[1, 2].map((i) => (
                <div key={i} className="mb-1 rounded-md bg-white/10 py-1.5 text-sm tabular-nums">{short(p[`${locus}_${i}`])}</div>
              ))}
              <div className="text-sm font-semibold">{locus}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}

/** One column per locus. Solid = the patient has it too; outlined = they do not. */
function DonorAlleles({ hla }) {
  const { t } = useI18n()
  return (
    <div role="group" aria-label={t('Donor alleles')} className="grid grid-cols-5 gap-2">
      {LOCI.map((locus) => {
        const info = hla.loci[locus]
        // Mark each donor allele at most once against the patient's pair.
        const left = [...info.patient]
        return (
          <div key={locus} className="text-center">
            {info.donor.map((allele, i) => {
              const at = left.indexOf(allele)
              if (at >= 0) left.splice(at, 1)
              return (
                <div key={i} className={`mb-1 rounded-md border py-1 text-sm tabular-nums ${
                  at >= 0 ? 'border-match bg-match text-white' : 'border-dashed border-miss bg-white font-bold text-miss'}`}>
                  {short(allele)}
                </div>
              )
            })}
            <div className="text-xs text-muted">{locus}</div>
          </div>
        )
      })}
    </div>
  )
}

// A plain word is quicker to read than a percentage alone.
function likelihood(value) {
  if (value >= 0.7) return 'Likely to donate'
  if (value >= 0.4) return 'May donate'
  return 'Unlikely to donate'
}

/** The few things worth checking, in one short line. */
function checks(d, t) {
  const notes = [
    t(d.secondary_parts.cmv === 1 ? 'CMV matches' : 'CMV differs'),
    t(d.abo === 'identical' ? 'same blood group (ABO)' : `ABO ${d.abo}`),
  ]
  if (d.needs_confirmatory_typing) notes.push(t('HLA typing is low resolution, so confirm it'))
  return notes.join('; ')
}

function Donor({ donor: d, needsConfirm, transplanted, onInitiate }) {
  const { t, lang } = useI18n()
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)

  async function click() {
    // A donor under the HLA threshold needs a second, explicit click.
    if (needsConfirm && !confirming) return setConfirming(true)
    setBusy(true)
    await onInitiate(d)
    setBusy(false)
    setConfirming(false)
  }

  return (
    <Panel className="p-6">
      <div className="grid gap-5 lg:grid-cols-[1fr_auto_1.5fr] lg:items-center xl:grid-cols-[13rem_6rem_1fr_12rem]">
        <div>
          <h3 className="text-xl font-semibold">{d.rank}. {d.name}</h3>
          <div className="text-muted">{t(d.sex === 'M' ? '{age} years, male' : '{age} years, female', { age: d.age })}, {t(d.city)}</div>
        </div>
        <div className="flex items-center gap-4">
          <div className="whitespace-nowrap"><span className="display text-6xl">{d.hla.score}</span><span className="text-muted">/10</span></div>
        </div>
        <DonorAlleles hla={d.hla} />
        <div className="lg:col-span-2 xl:col-span-1">
          <div className="font-bold">{t(likelihood(d.availability))} ({percent(d.availability)})</div>
          <div className="text-sm text-muted">{t('{km} km to collection center', { km: d.distance_km })}</div>
        <div className="mt-3 flex flex-wrap gap-2">
          {d.case_id ? (
            <Link to={`/pipeline?case=${d.case_id}`} className="font-semibold text-action underline">{t('Contact started: view progress')}</Link>
          ) : (
            <>
              <Button onClick={click} disabled={busy || transplanted}>
                {confirming ? t('Yes, contact despite low match') : t('Initiate contact')}
              </Button>
              {confirming && <Button kind="secondary" onClick={() => setConfirming(false)}>{t('Cancel')}</Button>}
            </>
          )}
        </div>
        </div>
      </div>

      <p className="mt-4 text-sm">{checks(d, t)}.</p>
      {d.contact && <div className="mt-3 max-w-md"><Contact contact={d.contact} /></div>}

      <details className="mt-3 border-t border-line pt-3">
        <summary className="font-semibold text-action">{t('Why this donor?')}</summary>
        <p className="mt-2 max-w-3xl">{lang === 'en' ? d.explanation : explanation(d, t, percent)}</p>
        <p className="mt-2 text-sm text-muted">{t('Overall score {score} out of 100. Blood group {group}. Donor ID {id}.', { score: d.final_score, group: d.blood_group, id: d.donor_id })}</p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full max-w-3xl text-left text-sm">
            <thead className="text-muted"><tr><th>{t('Locus')}</th><th>{t('Patient alleles')}</th><th>{t('Donor alleles')}</th></tr></thead>
            <tbody>
              {Object.entries(d.hla.loci).map(([locus, info]) => (
                <tr key={locus} className="border-t border-line">
                  <th className="py-1.5">{locus}</th>
                  <td className="py-1.5">{info.patient.join(', ')}</td>
                  <td className="py-1.5">{info.donor.join(', ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </Panel>
  )
}
