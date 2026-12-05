// Reads the main page content aloud with the browser's built-in speechSynthesis.
import { useCallback, useEffect, useRef, useState } from 'react'

const VOICE_LANG = { en: 'en-IN', hi: 'hi-IN', ta: 'ta-IN', te: 'te-IN', ml: 'ml-IN' }

// Some browsers load their voice list a moment after the page opens.
function loadVoices() {
  const synth = window.speechSynthesis
  if (synth.getVoices().length) return Promise.resolve(synth.getVoices())
  return new Promise((resolve) => {
    const done = () => resolve(synth.getVoices())
    synth.addEventListener('voiceschanged', done, { once: true })
    setTimeout(done, 1000)
  })
}

// An exact match (hi-IN) first, otherwise any voice for the same language.
function findVoice(voices, wanted) {
  const code = (v) => v.lang.replace('_', '-').toLowerCase()
  return voices.find((v) => code(v) === wanted.toLowerCase())
    ?? voices.find((v) => code(v).split('-')[0] === wanted.split('-')[0])
}

export default function useReadAloud(lang, pathname, target = 'content') {
  const [speaking, setSpeaking] = useState(false)
  const [unavailable, setUnavailable] = useState(false)
  const run = useRef(0) // goes up on every stop, so old callbacks are ignored

  const stop = useCallback(() => {
    run.current += 1
    window.speechSynthesis?.cancel()
    setSpeaking(false)
  }, [])

  // Stop when the page or the language changes.
  useEffect(() => () => { stop(); setUnavailable(false) }, [lang, pathname, stop])

  const toggle = async () => {
    if (speaking) return stop()
    setUnavailable(false)
    if (!window.speechSynthesis) return setUnavailable(true)

    stop()
    const mine = run.current
    setSpeaking(true)
    const voice = findVoice(await loadVoices(), VOICE_LANG[lang])
    if (mine !== run.current) return
    // Line by line: some browsers cut off one very long piece of speech.
    const lines = document.getElementById(target).innerText.split('\n').map((s) => s.trim()).filter(Boolean)
    if (!voice || !lines.length) {
      setSpeaking(false)
      if (!voice) setUnavailable(true)
      return
    }
    lines.forEach((line, i) => {
      const speech = new SpeechSynthesisUtterance(line)
      speech.voice = voice
      speech.lang = VOICE_LANG[lang]
      const finished = () => { if (mine === run.current && i === lines.length - 1) setSpeaking(false) }
      speech.onend = finished
      speech.onerror = finished
      window.speechSynthesis.speak(speech)
    })
  }

  return { speaking, unavailable, toggle }
}
