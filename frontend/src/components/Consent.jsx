// Assisted consent: staff and donor go through this together, in the donor's
// language, with read aloud. Nothing is pre-selected.
import { useState } from 'react'
import { Link } from 'react-router-dom'
import { LANGUAGES, useI18n } from '../i18n/index.jsx'
import useReadAloud from '../useReadAloud.js'
import { Button } from './ui.jsx'

export const CONSENT_POINTS = [
  'This hospital wants to check whether you can donate stem cells to a patient.',
  'We will use your name, age, contact details, blood group and tissue type (HLA), and later your test results.',
  'Hospital staff working on this case, the testing lab and the collection center can see them.',
  'You can say no. You can also change your mind later by telling the hospital, and the case will stop.',
  'Saying yes now does not force you to donate.',
]

export default function Consent({ donorName, busy, onDecide, onCancel }) {
  const { t, lang, setLang } = useI18n()
  const reader = useReadAloud(lang, 'consent', 'consent-text')
  const [explained, setExplained] = useState(false)

  return (
    <section className="mt-5 space-y-3 rounded-lg border border-line p-4" aria-label={t('Donor consent')}>
      <label className="flex items-center justify-between gap-3 font-semibold">
        <span>{t('Language')}</span>
        <select value={lang} onChange={(e) => setLang(e.target.value)} className="min-h-11 rounded-lg border border-line bg-white px-3">
          {LANGUAGES.map(([code, label]) => <option key={code} value={code} lang={code}>{label}</option>)}
        </select>
      </label>
      <Button kind="secondary" aria-pressed={reader.speaking} onClick={reader.toggle}>🔊 {t('Read aloud')}</Button>
      {reader.unavailable && <p role="status">{t('Voice not available for this language.')}</p>}
      <div id="consent-text" className="text-lg">
        <h3 className="mb-2 text-xl">{t('Donor consent')}: {donorName}</h3>
        <ul className="list-disc space-y-2 pl-5">
          {CONSENT_POINTS.map((point) => <li key={point}>{t(point)}</li>)}
        </ul>
      </div>
      <label className="flex gap-3 font-semibold">
        <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={explained} onChange={(e) => setExplained(e.target.checked)} />
        {t('The donor has heard or read this and answered for themselves.')}
      </label>
      <div className="flex flex-col gap-2">
        <Button disabled={busy || !explained} onClick={() => onDecide('given', lang)}>{t('Yes, I agree')}</Button>
        <Button kind="danger" disabled={busy || !explained} onClick={() => onDecide('declined', lang)}>{t('No, I do not agree')}</Button>
        <Button kind="secondary" onClick={onCancel}>{t('Cancel')}</Button>
      </div>
      <Link to="/privacy" className="inline-block text-sm text-action underline">{t('Privacy and consent')}</Link>
    </section>
  )
}
