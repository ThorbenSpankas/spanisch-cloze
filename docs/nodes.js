// Skill-node model (pure, testable). Every node is assessed independently.
// Grammar, vocabulary bands, chunks and topic areas have NO prerequisites; only the
// notes chain (n_a2 -> n_b1 -> n_b2) and the big archive keep their ordering.

export const ARCHIVE_PREFIXES = ['mt_', 'apkg_', 'master_', 'fill_', 'mta_'];
export const ARCHIVE_BATCH_SIZE = 50;
export const WORD_BAND_SIZE = 15;     // target cards per vocabulary band (balanced split per CEFR level)

// [id, track, label, prereqs]   tracks: G grammar, W vocabulary bands, C chunks, T topics, N notes/archive
export const CORE_NODES = [
  ['g_ser', 'G', 'Sein & Fragen', []],
  ['g_pres', 'G', 'Top-Verben Präsens', []],
  ['g_periph', 'G', 'Periphrasen', []],
  ['g_pron', 'G', 'Pronomen & Gustar', []],
  ['g_perf', 'G', 'Perfekt', []],
  ['g_por', 'G', 'Por/Para & Raum', []],
  ['g_past', 'G', 'Indefinido vs. Imperfecto', []],
  ['g_fut', 'G', 'Futuro & Condicional', []],
  ['g_imp', 'G', 'Imperativ', []],
  ['g_plusc', 'G', 'Pluscuamperfecto & Indirekt', []],
  ['g_subj', 'G', 'Subjuntivo & Si-Sätze', []],
  ['g_c1', 'G', 'C1 Grammatik', []],
  ['c_a2', 'C', 'Dialog & Chunks A1–A2', []],
  ['c_b1', 'C', 'Chunks & Alltag B1', []],
  ['c_b2', 'C', 'Chunks B2', []],
  ['t_alltag', 'T', 'Haushalt & Alltag', []],
  ['t_madrid', 'T', 'Madrid & Smalltalk', []],
  ['t_business', 'T', 'Business & E-Mail', []],
  ['t_quant', 'T', 'Quant & Finanzen', []],
  ['t_tech', 'T', 'Tech & Research', []],
  ['n_a2', 'N', 'Notizen A2', []],
  ['n_b1', 'N', 'Notizen B1', ['n_a2']],
  ['n_b2', 'N', 'Notizen B2–C1', ['n_b1']],
];

// Max. simultaneously "open" nodes per track (new cards flow only into these).
export const TRACK_CAPS = { G: 5, W: 3, C: 2, T: 2, N: 1 };

const TOPIC_BY_CATEGORY = {
  'Haushalt & Alltag': 't_alltag',
  'Vokabular': 't_alltag',
  'Smalltalk & Madrid': 't_madrid',
  'Madrid & Autónomo': 't_madrid',
  'Business & E-Mail': 't_business',
  'Quant & Finanzen': 't_quant',
  'Tech & Research': 't_tech',
};

export function isArchiveId(id) {
  return ARCHIVE_PREFIXES.some(p => (id || '').startsWith(p));
}

export function coreNode(id, category, cefr) {
  if (/^(ck_01_|ser_)/.test(id)) return 'g_ser';
  if (id.startsWith('ck_02_')) return 'g_pres';
  if (id.startsWith('ck_03_')) return 'g_periph';
  if (/^(ck_05_|pronomen_|reflexiv_)/.test(id)) return 'g_pron';
  if (id.startsWith('ck_06_')) return 'g_perf';
  if (/^(ck_11_|por_|para_|konnektor_)/.test(id)) return 'g_por';
  if (/^(ck_07_|imperfecto_|indefinido_)/.test(id)) return 'g_past';
  if (/^(ck_09_|condicional_)/.test(id)) return 'g_fut';
  if (id.startsWith('ck_10_')) return 'g_imp';
  if (id.startsWith('ck_08_')) return 'g_plusc';
  if (/^(ck_12_|subjuntivo_)/.test(id)) return 'g_subj';
  if (id.startsWith('exp_') && category === 'C1 Grammatik') return 'g_c1';
  if (id.startsWith('freq_') && cefr === 'A1') return 'w_a1';
  if (id.startsWith('freq_') && cefr === 'A2') return 'w_a2';
  if (id.startsWith('freq_')) return 'w_b1';
  if (/^(exp_|cv_|vokabel_)/.test(id) && TOPIC_BY_CATEGORY[category]) return TOPIC_BY_CATEGORY[category];
  if (id.startsWith('ck_04_') || (id.startsWith('chunk_') && (cefr === 'A1' || cefr === 'A2'))) return 'c_a2';
  if ((/^(chunk_|exp_|cv_|vokabel_)/.test(id) && cefr === 'B1') || id.startsWith('unterricht_')) return 'c_b1';
  if (/^(chunk_|exp_|cv_|vokabel_)/.test(id)) return 'c_b2';
  if (id.startsWith('notizen_') && (cefr === 'A1' || cefr === 'A2')) return 'n_a2';
  if (id.startsWith('notizen_') && cefr === 'B1') return 'n_b1';
  return 'n_b2';
}

function archiveTier(c) {
  if (c.cefr === 'A1' || c.cefr === 'A2') return 0;
  if (c.cefr === 'B1' && c.category === 'Michel Thomas (Sätze)') return 1;
  if (c.cefr === 'B1' && c.category === 'Read2Speak & Bücher') return 2;
  if (c.cefr === 'B1') return 3;
  return 4;
}

const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

// cards: [{id, category, cefr}] -> Map(cardId -> nodeId)
export function assignNodes(cards) {
  const nodeMap = new Map();
  const archive = [];
  const vocab = new Map(); // base node (w_a1 ...) -> cards
  for (const c of cards) {
    if (isArchiveId(c.id)) { archive.push(c); continue; }
    const nid = coreNode(c.id, c.category, c.cefr);
    if (nid.startsWith('w_')) {
      if (!vocab.has(nid)) vocab.set(nid, []);
      vocab.get(nid).push(c);
    } else {
      nodeMap.set(c.id, nid);
    }
  }
  // vocabulary: frequency/id order within CEFR level, split into balanced bands
  for (const [base, list] of vocab) {
    list.sort(byId);
    const bands = Math.max(1, Math.ceil(list.length / WORD_BAND_SIZE));
    list.forEach((c, i) => nodeMap.set(c.id, `${base}_${Math.floor((i * bands) / list.length) + 1}`));
  }
  archive.sort((a, b) => (archiveTier(a) - archiveTier(b)) || byId(a, b));
  archive.forEach((c, i) => {
    nodeMap.set(c.id, `a_${String(Math.floor(i / ARCHIVE_BATCH_SIZE)).padStart(2, '0')}`);
  });
  return nodeMap;
}

// [id, track, label, prereqs] for every node that has cards (static + vocab bands + archive waves)
export function buildNodesMeta(nodeMap) {
  const ids = new Set(nodeMap.values());
  const meta = CORE_NODES.map(n => [...n]);
  const vocabIds = [...ids].filter(k => /^w_/.test(k)).sort();
  for (const id of vocabIds) {
    const m = /^w_(a1|a2|b1)_(\d+)$/.exec(id);
    meta.push([id, 'W', `Wortschatz ${m[1].toUpperCase()} · ${m[2]}`, []]);
  }
  const archiveIds = [...ids].filter(k => k.startsWith('a_')).sort();
  archiveIds.forEach((aid, idx) => {
    meta.push([aid, 'N', `Archiv ${idx + 1}`, idx === 0 ? ['n_b2'] : [archiveIds[idx - 1]]]);
  });
  return { meta, archiveIds };
}
