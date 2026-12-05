import { useI18n } from '../i18n/index.jsx'
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { percent, useApi } from '../api.js'
import BarCard from '../components/charts.jsx'
import { BLUE, ORANGE } from '../components/colors.js'
import { Figures, PageTitle, Panel, Status, Tabs } from '../components/ui.jsx'

const VIEWS = [['matching', 'Matching'], ['donors', 'Where donors are'], ['dropout', 'Why donors drop out']]

export default function Analytics() {
  const { t } = useI18n()
  const { data, error } = useApi('/analytics')
  const [view, setView] = useState('matching')
  if (!data) return <><PageTitle title={t('Insights')} /><Status error={error} loading={!error} /></>

  const { matching: m, registry: r, pipeline } = data
  const distribution = m.best_score_distribution.map((d) => ({ ...d, label: `${d.score}/10` }))
  const named = (rows) => rows.map((row) => ({ ...row, group: t(row.group) }))
  const dropout = (title, rows, labelWidth, note) => (
    <BarCard title={t(title)} note={note && t(note)} data={named(rows)} labelKey="group" valueKey="dropout_rate"
      valueName={t('Dropout rate')} format={percent} labelWidth={labelWidth} />
  )

  return (
    <>
      <PageTitle title={t('Insights')}>
        {t('Synthetic data. Dropout patterns come from the formula that generated the data, not from real donors.')}
      </PageTitle>
      <Figures items={[
        [t('Registered donors'), r.total_donors.toLocaleString('en-IN')],
        [t('Patients matched at {n}/10+', { n: m.threshold }), t('{a} of {b}', { a: m.patients_with_match, b: m.waiting_patients })],
        [t('Donor dropout rate'), percent(r.dropout_rate)],
        [t('Low-resolution typing'), percent(r.low_resolution_share), t('Needs a confirming test')],
      ]} />
      <div className="mt-6 mb-4"><Tabs label={t('Choose a view')} options={VIEWS.map(([key, text]) => [key, t(text)])} value={view} onChange={setView} /></div>

      {view === 'matching' && (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          <BarCard title={t('Best match available to each patient')} note={t('Number of waiting patients')} data={distribution}
            labelKey="label" valueKey="patients" valueName={t('Patients')} labelWidth={50}
            colorFor={(row) => (row.score >= m.threshold ? BLUE : ORANGE)}
            legend={[[BLUE, t('{n}/10 or better', { n: m.threshold })], [ORANGE, t('Below threshold')]]} />
          <BarCard title={t('Cases at each step')} note={t('Stopped cases not shown: {n}', { n: data.closed_cases })}
            data={pipeline.map((row) => ({ ...row, stage: t(row.stage) }))}
            labelKey="stage" valueKey="cases" valueName={t('Cases')} labelWidth={150} />
          <Panel className="p-5 lg:col-span-2">
            <h2 className="text-lg font-bold">{t('{n} patients have no {threshold}/10 donor', { n: m.patients_without_match.length, threshold: m.threshold })}</h2>
            <div className="mt-2 max-h-96 overflow-auto">
              <table className="w-full text-left">
                <thead className="text-sm text-muted"><tr><th>{t('Patient')}</th><th>{t('Diagnosis')}</th><th>{t('Best match')}</th></tr></thead>
                <tbody>
                  {m.patients_without_match.map((g) => (
                    <tr key={g.patient_id} className="border-t border-line">
                      <td className="py-2"><Link className="text-action underline" to={`/patients/${g.patient_id}`}>{g.patient_id}</Link></td>
                      <td className="py-2">{t(g.diagnosis)}</td>
                      <td className="py-2">{g.best_score}/10</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Panel>
        </div>
      )}

      {view === 'donors' && (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          <BarCard title={t('Donors by state')} data={named(r.donors_by_state)} labelKey="group" valueKey="donors" valueName={t('Donors')} />
          <BarCard title={t('Donors by region')} data={named(r.donors_by_region)} labelKey="group" valueKey="donors" valueName={t('Donors')} labelWidth={80} />
        </div>
      )}

      {view === 'dropout' && (
        <div className="grid items-start gap-4 lg:grid-cols-2">
          {dropout('By registration year', r.dropout_by_registration_year, 50, 'Early years have very few donors')}
          {dropout('By how they registered', r.dropout_by_source, 150)}
          {dropout('By age', r.dropout_by_age_band, 50)}
          {dropout('By city tier', r.dropout_by_city_tier, 30)}
          {dropout('By region', r.donors_by_region, 80)}
        </div>
      )}
    </>
  )
}
