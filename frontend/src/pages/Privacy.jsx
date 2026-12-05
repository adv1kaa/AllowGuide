import { useI18n } from '../i18n/index.jsx'
import { PageTitle, Panel } from '../components/ui.jsx'

const SECTIONS = [
  ["What is collected, and why", [
    "Donors: name, age, sex, weight, city, blood group, CMV status, tissue type (HLA), registration and follow-up history. Used to find a match and estimate availability.",
    "Patients: name, age, diagnosis, disease stage, blood group, CMV status and tissue type. Used for matching and urgency.",
    "Chatbot: the question you type is sent to Google Gemini. Do not type names or health details.",
  ]],
  ["How consent is taken and withdrawn", [
    "After the first call, staff go through the consent screen with the donor in their language. The case cannot move on without a yes.",
    "The donor can withdraw at any time before the case is finished. The case stops, contact details are hidden and the donor is not suggested again.",
    "Each decision is kept with the time, language and staff ID.",
  ]],
  ["Who can see what", [
    "Contact details are shown only while a case is active.",
    "In this prototype every signed-in user sees all cases, and the sign-in is not real security. A real system needs verified accounts and access by hospital and role.",
    "All data here is synthetic. There are no real people.",
  ]],
]

export default function Privacy() {
  const { t } = useI18n()
  return (
    <>
      <PageTitle title={t('Privacy and consent')} />
      <div className="space-y-4">
        {SECTIONS.map(([heading, items]) => (
          <Panel key={heading} className="p-6">
            <h2 className="mb-3 text-xl">{t(heading)}</h2>
            <ul className="max-w-3xl list-disc space-y-2 pl-5">{items.map((x) => <li key={x}>{t(x)}</li>)}</ul>
          </Panel>
        ))}
      </div>
    </>
  )
}
