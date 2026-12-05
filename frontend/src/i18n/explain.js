// "Why this donor?" in the chosen language. English keeps the server's paragraph.
const sentence = (text) => text.replace(/\.?$/, '.')

// The server sends reasons as English sentences; translate their fixed wording.
function reason(r, t) {
  let text = r.text.replace(/ (raises|lowers) score$/, '')
  const values = {}
  const source = text.match(/^Registered through: (.+)$/)
  if (source) {
    text = 'Registered through: {source}'
    values.source = t(source[1])
  } else {
    const names = ['a', 'b']
    let i = 0
    text = text.replace(/\d+(\.\d+)?/g, (number) => {
      const name = names[i++]
      values[name] = number
      return `{${name}}`
    })
  }
  return t(`{reason} (${r.effect} score)`, { reason: t(text, values) })
}

export function explanation(d, t, percent) {
  const parts = [t('{score}/10 HLA match.', { score: d.hla.score })]
  if (d.hla.mismatched_loci.length) parts.push(t('Mismatch at {loci}.', { loci: d.hla.mismatched_loci.join(', ') }))
  parts.push(t('Predicted availability {value}.', { value: percent(d.availability) }))
  parts.push(sentence(d.reasons.map((r) => reason(r, t)).join('; ')))
  parts.push(sentence(t(d.sex === 'M' ? '{age} years, male' : '{age} years, female', { age: d.age })))
  parts.push(sentence(t(d.secondary_parts.cmv === 1 ? 'CMV matches' : 'CMV differs')))
  parts.push(sentence(d.abo === 'identical' ? t('same blood group (ABO)') : t(`ABO ${d.abo}`)))
  parts.push(t('{km} km to {center}.', { km: d.distance_km, center: d.apheresis_center.name }))
  if (d.needs_confirmatory_typing) parts.push(sentence(t('HLA typing is low resolution, so confirm it')))
  return parts.join(' ')
}
