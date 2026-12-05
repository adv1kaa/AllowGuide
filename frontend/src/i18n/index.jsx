// Very small translation system.
//   const { t } = useI18n()
//   t('Waiting {days} days', { days: 5 })
// If a translation is missing, the English text is shown.
import { createContext, useContext, useEffect, useState } from 'react'
import hindiTamil from './translations.js'
import teluguMalayalam from './translations-te-ml.js'
import dataWords from './translations-data.js'

export const LANGUAGES = [['en', 'English'], ['hi', 'हिंदी'], ['ta', 'தமிழ்'], ['te', 'తెలుగు'], ['ml', 'മലയാളം']]

// Where each language lives: [file, position inside the entry]
const SOURCES = {
  hi: [hindiTamil, 0], ta: [hindiTamil, 1],
  te: [teluguMalayalam, 0], ml: [teluguMalayalam, 1],
}

const DATA_COLUMN = { hi: 0, ta: 1, te: 2, ml: 3 }

const Context = createContext(null)

function readLanguage() {
  try {
    const saved = localStorage.getItem('language')
    return LANGUAGES.some(([code]) => code === saved) ? saved : 'en'
  } catch {
    return 'en'
  }
}

export function LanguageProvider({ children }) {
  const [lang, setLang] = useState(readLanguage)

  useEffect(() => {
    document.documentElement.lang = lang // lets screen readers pronounce correctly
    try { localStorage.setItem('language', lang) } catch { /* private window */ }
  }, [lang])

  const t = (text, values = {}) => {
    const [words, column] = SOURCES[lang] ?? []
    const translated = words?.[text]?.[column] ?? dataWords[text]?.[DATA_COLUMN[lang]] ?? text // English has no source
    return translated.replace(/\{(\w+)\}/g, (match, name) => values[name] ?? match)
  }

  return <Context.Provider value={{ t, lang, setLang }}>{children}</Context.Provider>
}

// eslint-disable-next-line react-refresh/only-export-components
export const useI18n = () => useContext(Context)
