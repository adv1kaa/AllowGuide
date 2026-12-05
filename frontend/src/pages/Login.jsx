// DEMO sign-in screen. It does NOT check who you are and does not protect the
// data: the backend has no accounts. The password is never stored or sent.
import { useState } from 'react'
import { useApi } from '../api.js'
import { Button, PageTitle, Panel, Status } from '../components/ui.jsx'
import { useI18n } from '../i18n/index.jsx'

const FIELD = 'mt-1 min-h-11 w-full rounded-lg border border-line bg-white px-3'

export default function Login({ onSignIn }) {
  const { t } = useI18n()
  const centers = useApi('/centers')
  const [hospital, setHospital] = useState('')
  const [staffId, setStaffId] = useState('')
  const [password, setPassword] = useState('')
  const [missing, setMissing] = useState(false)
  const hospitals = centers.data?.filter((c) => c.type === 'Transplant Hospital') ?? []

  function submit(event) {
    event.preventDefault()
    if (!hospital || !staffId.trim() || !password) return setMissing(true)
    onSignIn({ hospital, staffId: staffId.trim() })
  }

  return (
    <>
      <PageTitle title={t('Hospital sign in')}>{t('Stem cell donor coordination')}</PageTitle>
      <Panel className="mx-auto max-w-md p-7">
        <p className="mb-5 rounded-lg border-l-4 border-miss bg-orange-50 p-3 text-sm">
          {t('Demo only: any staff ID and password will work. This is not real security.')}
        </p>
        <Status error={centers.error} />
        <form onSubmit={submit} noValidate className="space-y-4">
          <label className="block font-semibold">
            {t('Hospital')}
            <select value={hospital} onChange={(e) => setHospital(e.target.value)} className={FIELD}>
              <option value="">{t('Choose your hospital')}</option>
              {hospitals.map((c) => <option key={c.center_id} value={c.name}>{c.name}</option>)}
            </select>
          </label>
          <label className="block font-semibold">
            {t('Staff ID')}
            <input value={staffId} onChange={(e) => setStaffId(e.target.value)} autoComplete="off" className={FIELD} />
          </label>
          <label className="block font-semibold">
            {t('Password')}
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="off" className={FIELD} />
          </label>
          {missing && <p role="alert" className="text-alert">{t('Choose a hospital and enter your staff ID and password.')}</p>}
          <Button type="submit" className="w-full">{t('Sign in')}</Button>
        </form>
      </Panel>
    </>
  )
}
