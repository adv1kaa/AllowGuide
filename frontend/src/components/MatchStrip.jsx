import { useI18n } from '../i18n/index.jsx'

// Ten blocks: two for each HLA locus. Filled = matched, outlined = not matched.
export default function MatchStrip({ hla }) {
  const { t } = useI18n()
  const summary = hla.mismatched_loci.length ? `, ${t('mismatch at {loci}', { loci: hla.mismatched_loci.join(', ') })}` : ''
  return (
    <div role="img" aria-label={t('HLA match {score} of 10', { score: hla.score }) + summary} className="flex gap-2">
      {Object.entries(hla.loci).map(([locus, info]) => (
        <div key={locus} className="text-center">
          <div className="flex gap-0.5">
            {[0, 1].map((i) => (
              <span key={i}
                className={`h-5 w-3 rounded-[2px] ${i < info.matched ? 'bg-match' : 'border-2 border-miss bg-white'}`} />
            ))}
          </div>
          <div className={`mt-0.5 text-xs ${info.matched < 2 ? 'font-bold text-miss' : 'text-muted'}`}>{locus}</div>
        </div>
      ))}
    </div>
  )
}
