// The record of what happened on a case, who did it and when.
import { useI18n } from '../i18n/index.jsx'
import { useApi } from '../api.js'

// The server stores events as English sentences; translate their fixed wording.
function describe(event, t) {
  const [, text, by] = event.match(/^(.*?)(?: \(by (.*)\))?$/)
  let words = t(text)
  let m
  if ((m = text.match(/^Created at stage: (.+)$/))) words = t('Created at stage: {stage}', { stage: t(m[1]) })
  else if ((m = text.match(/^Moved to: (.+?)(?: at (.+))?$/))) words = t('Moved to: {stage}', { stage: t(m[1]) }) + (m[2] ? `, ${m[2]}` : '')
  else if ((m = text.match(/^Closed: (.+)$/))) words = t('Closed: {reason}', { reason: t(m[1]) })
  return { words, by }
}

export default function CaseHistory({ caseId }) {
  const { t } = useI18n()
  const { data } = useApi(`/pipeline/${caseId}`)
  if (!data) return null
  return (
    <details className="mt-5 border-t border-line pt-3">
      <summary className="font-semibold">{t('History of this case')}</summary>
      <ol className="mt-2 space-y-2 text-sm">
        {data.history.map((e, i) => {
          const { words, by } = describe(e.event, t)
          return (
            <li key={i}>
              <div>{words}</div>
              <div className="text-muted">{e.at.replace('T', ' ')}{by && `, ${by}`}</div>
            </li>
          )
        })}
      </ol>
    </details>
  )
}
