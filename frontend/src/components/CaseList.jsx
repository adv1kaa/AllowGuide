// Simple view of the cases: one row each, most urgent first.
import { useI18n } from '../i18n/index.jsx'
import { useState } from 'react'
import { NEXT_LABEL } from './stages.js'
import { Button, Level, Panel, Tabs } from './ui.jsx'

const URGENCY_ORDER = ['Critical', 'High', 'Medium', 'Low']

// Unfinished cases first, then by urgency.
function byPriority(a, b) {
  return (a.status === 'completed') - (b.status === 'completed')
    || URGENCY_ORDER.indexOf(a.urgency_level) - URGENCY_ORDER.indexOf(b.urgency_level)
    || a.case_id - b.case_id
}

export default function CaseList({ cases, stages, onOpen }) {
  const { t } = useI18n()
  const [stage, setStage] = useState('All')
  const shown = cases.filter((c) => stage === 'All' || c.stage === stage).sort(byPriority)
  const options = ['All', ...stages].map((s) =>
    [s, `${t(s)} (${s === 'All' ? cases.length : cases.filter((c) => c.stage === s).length})`])

  return (
    <>
      <Tabs label={t('Filter by step')} options={options} value={stage} onChange={setStage} />
      <Panel className="mt-4">
        <ul className="divide-y divide-line">
          {shown.map((c) => {
            const step = stages.indexOf(c.stage)
            const done = c.status === 'completed'
            const action = done ? 'View case'
              : c.consent !== 'given' && step + 1 >= stages.indexOf('Confirmatory Typing') ? 'Ask for consent with the donor'
                : NEXT_LABEL[stages[step + 1]]
            return (
              <li key={c.case_id} className="grid gap-3 p-4 lg:grid-cols-[1.3fr_1.3fr_15rem] lg:items-center">
                <div>
                  <div className="display text-xl">{c.patient_name}</div>
                  <div className="text-sm text-muted">{t('Donor {name}', { name: c.donor_name })}</div>
                  {!done && <div className="text-sm"><Level level={c.urgency_level} /></div>}
                </div>
                <div>
                  <div aria-hidden="true" className="flex max-w-xs gap-1">
                    {stages.map((s, i) => (
                      <span key={s}
                        className={`h-2.5 flex-1 rounded-sm ${i <= step ? (done ? 'bg-match' : 'bg-action') : 'bg-line'}`} />
                    ))}
                  </div>
                  <div className="mt-1 font-semibold">{t(c.stage)}</div>
                  <div className="text-sm text-muted">{t('Step {n} of {total}', { n: step + 1, total: stages.length })}</div>
                </div>
                <Button kind={done ? 'secondary' : 'primary'} onClick={() => onOpen(c.case_id)}
                  aria-label={`${t(action)}, ${c.patient_name}`}>
                  {t(action)}
                </Button>
              </li>
            )
          })}
          {!shown.length && <li className="p-4 text-muted">{t('No cases here. Choose All or clear the search.')}</li>}
        </ul>
      </Panel>
    </>
  )
}
