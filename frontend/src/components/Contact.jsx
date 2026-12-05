import { useI18n } from '../i18n/index.jsx'

// Shown only after a case has been started with a donor.
export default function Contact({ contact }) {
  const { t } = useI18n()
  if (!contact) return null
  return (
    <div className="rounded-md bg-action-soft p-3">
      <div>{t('Phone')} <a className="font-bold underline" href={`tel:${contact.phone.replaceAll(' ', '')}`}>{contact.phone}</a></div>
      <div className="break-all">{t('Email')} <a className="font-bold underline" href={`mailto:${contact.email}`}>{contact.email}</a></div>
      <div className="mt-1 text-sm text-muted">{t(contact.note)}</div>
    </div>
  )
}
