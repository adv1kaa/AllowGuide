// Donor chatbot: answers from rag/docs with sources, otherwise a general answer without a source.
import { useI18n } from '../i18n/index.jsx'
import { useState } from 'react'
import { api, useApi } from '../api.js'
import { Button, PageTitle, Panel, Status } from '../components/ui.jsx'

const EXAMPLES = ['Who can donate stem cells?', 'क्या दान करने में दर्द होता है?', 'ஸ்டெம் செல் தானம் எப்படி செய்யப்படுகிறது?']

export default function Chat() {
  const { t } = useI18n()
  const status = useApi('/chat/status')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState(null)
  const documents = status.data?.documents ?? []

  async function ask(text) {
    if (busy || text.trim().length < 2) return
    setBusy(true)
    setError(null)
    try {
      const reply = await api('/chat', { question: text.trim() })
      setMessages((all) => [...all, { question: text.trim(), ...reply }])
      setQuestion('')
    } catch (e) {
      setError(e.message)
    }
    setBusy(false)
  }

  return (
    <div className="max-w-3xl">
      <PageTitle title={t('Donor help')}>
        {t('Ask in any language. Answers from the documents listed below show their source; other answers are general AI answers. Questions are sent to Google Gemini, so do not type personal or patient details.')}
      </PageTitle>
      <Status error={status.error} loading={!status.data && !status.error} />
      {status.data && !documents.length && (
        <p className="mb-4 rounded-md border-l-4 border-miss bg-orange-50 p-4">
          {t('No documents yet. Put the donor FAQ PDFs in the rag/docs folder, then reload this page.')}
        </p>
      )}
      {documents.length > 0 && <p className="mb-4 text-sm text-muted">{t('Documents: {list}', { list: documents.join(', ') })}</p>}

      <div aria-live="polite" className="space-y-4">
        {messages.map((m, i) => (
          <Panel key={i} className="p-5">
            <p className="font-bold">{m.question}</p>
            <p className="mt-2 whitespace-pre-wrap">{m.answer}</p>
            {m.sources.length > 0 && (
              <div className="mt-3 border-t border-line pt-3 text-sm">
                {m.sources.map((s, j) => (
                  <details key={j}>
                    <summary className="text-action">{t('Source: {file}', { file: s.file })}{s.page ? `, ${t('page {page}', { page: s.page })}` : ''}</summary>
                    <p className="mt-1 mb-2 text-muted">{s.excerpt}…</p>
                  </details>
                ))}
              </div>
            )}
          </Panel>
        ))}
      </div>

      {!messages.length && documents.length > 0 && (
        <div className="mb-4 flex flex-wrap gap-2">
          {EXAMPLES.map((text) => (
            <Button key={text} kind="secondary" disabled={busy} onClick={() => ask(text)}>{text}</Button>
          ))}
        </div>
      )}

      <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); ask(question) }}>
        <input value={question} onChange={(e) => setQuestion(e.target.value)} maxLength={500}
          aria-label={t('Your question')} placeholder={t('Ask about donating')}
          className="min-h-11 min-w-0 flex-1 rounded-lg border border-line bg-white px-4" />
        <Button type="submit" disabled={busy || !documents.length}>{busy ? t('Finding answer…') : t('Send question')}</Button>
      </form>
      {error && <div className="mt-3"><Status error={error} /></div>}
    </div>
  )
}
