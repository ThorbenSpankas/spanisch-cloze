// Translation tasks ("Übersetze ins Spanische"): the German sentence is shown, the learner types the whole
// Spanish sentence. Pure helpers (mirrored by translate.py; parity-tested).

export const TRANSLATE_P = 0.3;       // chance that an eligible, already known card is asked as translation
export const TRANSLATE_MIN_REPS = 2;  // seen at least twice as cloze first (recognition -> production)
export const CLOSE_RATIO = 0.92;      // >= : counts as "fast richtig" (Hard), e.g. a typo

const countWords = s => (s.trim() ? s.trim().split(/\s+/).length : 0);

export function stripAccents(s) {
  return s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
}

// {es: full Spanish sentence, de: German sentence} or null when the card is not a sentence translation.
export function translationTask(card) {
  const sentence = (card?.sentence || '').trim();
  const target = (card?.target || '').trim();
  const de = ((card?.translation || '') || (card?.hint || '')).trim();
  if (!sentence || !target || !de) return null;
  if (sentence.split('____').length !== 2) return null;
  if (/^Spanisch für/i.test(sentence)) return null;
  if (/[…;]|\.\.\./.test(sentence) || /[…;]|\.\.\./.test(de) || target.includes('/')) return null;
  const es = sentence.replace('____', target);
  if (countWords(es) < 4 || countWords(de) < 3) return null;
  return { es, de };
}

export function normalize(s) {
  return s
    .toLowerCase()
    .replace(/[¿?¡!.,;:"“”„«»'’()\-–—]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function levenshtein(a, b) {
  const m = a.length, n = b.length;
  if (!m) return n;
  if (!n) return m;
  let prev = Array.from({ length: n + 1 }, (_, j) => j);
  for (let i = 1; i <= m; i++) {
    const cur = [i];
    for (let j = 1; j <= n; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    }
    prev = cur;
  }
  return prev[n];
}

// -> {kind: 'exact'|'accent'|'close'|'wrong', ok, ratio}
export function gradeTranslation(answer, expected) {
  const a = normalize(answer), e = normalize(expected);
  if (a === e) return { kind: 'exact', ok: true, ratio: 1 };
  const sa = stripAccents(a), se = stripAccents(e);
  if (sa === se) return { kind: 'accent', ok: true, ratio: 1 };
  const ratio = 1 - levenshtein(sa, se) / Math.max(sa.length, se.length, 1);
  return ratio >= CLOSE_RATIO ? { kind: 'close', ok: true, ratio } : { kind: 'wrong', ok: false, ratio };
}
