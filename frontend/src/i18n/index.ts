import { useCallback, useMemo, useState } from 'react';
import { en, tr, type TranslationKey } from './translations';

export type Lang = 'tr' | 'en';

const STORAGE_KEY = 'netconnection.lang';
const dictionaries = { tr, en } as const;

function readStoredLang(): Lang {
  try {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (stored === 'en' || stored === 'tr') return stored;
  } catch {
    /* ignore */
  }
  return 'tr';
}

export function useI18n() {
  const [lang, setLangState] = useState<Lang>(readStoredLang);

  const setLang = useCallback((next: Lang) => {
    setLangState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
    } catch {
      /* ignore */
    }
  }, []);

  const t = useCallback(
    (key: TranslationKey, vars?: Record<string, string | number>) => {
      let text: string = dictionaries[lang][key] ?? dictionaries.tr[key] ?? key;
      if (vars) {
        for (const [k, v] of Object.entries(vars)) {
          text = text.replace(`{${k}}`, String(v));
        }
      }
      return text;
    },
    [lang]
  );

  const locale = useMemo(() => (lang === 'en' ? 'en-US' : 'tr-TR'), [lang]);

  return { lang, setLang, t, locale };
}
