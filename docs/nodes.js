// Skill-node model (pure, testable; mirrored 1:1 by nodes.py on the laptop).
// Every node is assessed independently - there are NO prerequisites between nodes.
// How fast new content flows into a node is controlled by TRACK_CAPS (max. open nodes per track)
// and by the per-node health (see adapt.js).

import GROUPS from './groups.js';

export const ARCHIVE_PREFIXES = ['mt_', 'apkg_', 'master_', 'fill_', 'mta_'];
export const ARCHIVE_BAND_SIZE = 40;  // cards per archive band (per source group)
export const BAND_SIZE = 20;          // max. cards per vocabulary / chunk band
export const NOTES_LESSONS_PER_BAND = 3;

// [id, track, label, prereqs]   tracks: G grammar, W vocabulary, C chunks, T topics, N notes, A_<x> archive source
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
  ['t_alltag', 'T', 'Haushalt & Alltag', []],
  ['t_madrid', 'T', 'Madrid & Smalltalk', []],
  ['t_business', 'T', 'Business & E-Mail', []],
  ['t_quant', 'T', 'Quant & Finanzen', []],
  ['t_tech', 'T', 'Tech & Research', []],
  ['c_misc', 'C', 'Weitere Chunks', []],
  ['n_unterricht', 'U', 'Unterricht (eigene Karten)', []],
];

// Max. simultaneously "open" nodes per track (new cards flow only into these). Unlisted tracks: 1.
export const TRACK_CAPS = { G: 4, W: 3, C: 2, T: 2, N: 1 };

const TOPIC_BY_CATEGORY = {
  'Haushalt & Alltag': 't_alltag',
  'Vokabular': 't_alltag',
  'Smalltalk & Madrid': 't_madrid',
  'Madrid & Autónomo': 't_madrid',
  'Business & E-Mail': 't_business',
  'Quant & Finanzen': 't_quant',
  'Tech & Research': 't_tech',
};

const ARCHIVE_GROUP_BY_CATEGORY = [
  ['Vokabeln', 'v'],
  ['Texte', 't'],
  ['Read2Speak', 'r'],
  ['Sätze', 's'],
];
const ARCHIVE_LABELS = { v: 'Michel Thomas Vokabeln', t: 'Michel Thomas Texte', r: 'Read2Speak & Bücher', s: 'Michel Thomas Sätze', m: 'Alle Quellen (Mix)' };

export function isArchiveId(id) {
  return ARCHIVE_PREFIXES.some(p => (id || '').startsWith(p));
}

function archiveGroup(category) {
  for (const [needle, g] of ARCHIVE_GROUP_BY_CATEGORY) if ((category || '').includes(needle)) return g;
  return 'm';
}

// Static node, or a banded-group base ('w_v', 'c_zeit', ...), or a notes marker ('notes:<lesson>').
export function coreNode(id, category) {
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
  const g = GROUPS.groups[id];
  if (g) return g;
  if (/^(exp_|cv_|vokabel_)/.test(id) && TOPIC_BY_CATEGORY[category]) return TOPIC_BY_CATEGORY[category];
  const m = /^notizen_(\d+)_/.exec(id);
  if (m) return `notes:${m[1]}`;
  if (id.startsWith('unterricht_')) return 'n_unterricht';
  return 'c_misc';
}

const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);
const CEFR_RANK = { A1: 0, A2: 1, B1: 2, B2: 3, C1: 4, C2: 5 };
const cefrRank = c => (c.cefr in CEFR_RANK ? CEFR_RANK[c.cefr] : 6);

function banded(list, maxSize, nameOf, nodeMap) {
  const bands = Math.max(1, Math.ceil(list.length / maxSize));
  list.forEach((c, i) => nodeMap.set(c.id, nameOf(Math.floor((i * bands) / list.length) + 1)));
}

// cards: [{id, category, cefr}] -> Map(cardId -> nodeId)
export function assignNodes(cards) {
  const nodeMap = new Map();
  const grouped = new Map();   // banded base -> cards
  const lessons = new Map();   // lesson number -> cards
  const archive = new Map();   // archive group letter -> cards
  for (const c of cards) {
    if (isArchiveId(c.id)) {
      const g = archiveGroup(c.category);
      if (!archive.has(g)) archive.set(g, []);
      archive.get(g).push(c);
      continue;
    }
    const nid = coreNode(c.id, c.category);
    if (nid.startsWith('notes:')) {
      const l = nid.slice(6);
      if (!lessons.has(l)) lessons.set(l, []);
      lessons.get(l).push(c);
    } else if (/^(w|c)_/.test(nid) && GROUPS.labels[nid]) {
      if (!grouped.has(nid)) grouped.set(nid, []);
      grouped.get(nid).push(c);
    } else {
      nodeMap.set(c.id, nid);
    }
  }
  for (const [base, list] of grouped) {
    list.sort(byId);
    banded(list, BAND_SIZE, b => `${base}_${b}`, nodeMap);
  }
  const lessonIds = [...lessons.keys()].sort();
  lessonIds.forEach((l, i) => {
    const band = Math.floor(i / NOTES_LESSONS_PER_BAND) + 1;
    for (const c of lessons.get(l)) nodeMap.set(c.id, `n_l_${String(band).padStart(2, '0')}`);
  });
  for (const [g, list] of archive) {
    list.sort((a, b) => (cefrRank(a) - cefrRank(b)) || byId(a, b));
    list.forEach((c, i) => nodeMap.set(c.id, `a_${g}_${String(Math.floor(i / ARCHIVE_BAND_SIZE) + 1).padStart(2, '0')}`));
  }
  return nodeMap;
}

// [id, track, label, prereqs] for every node that has cards (static + bands + notes + archive).
export function buildNodesMeta(nodeMap) {
  const ids = new Set(nodeMap.values());
  const meta = CORE_NODES.map(n => [...n]);

  const perBase = new Map();
  for (const id of ids) {
    const m = /^((?:w|c)_[a-z]+)_(\d+)$/.exec(id);
    if (m && GROUPS.labels[m[1]]) perBase.set(m[1], Math.max(perBase.get(m[1]) || 0, Number(m[2])));
  }
  for (const base of [...perBase.keys()].sort()) {
    const n = perBase.get(base);
    for (let b = 1; b <= n; b++) {
      meta.push([`${base}_${b}`, base[0].toUpperCase(), n > 1 ? `${GROUPS.labels[base]} · ${b}` : GROUPS.labels[base], []]);
    }
  }

  const lessonsOfBand = new Map();
  for (const [cid, nid] of nodeMap) {
    const m = /^notizen_(\d+)_/.exec(cid);
    if (m && nid.startsWith('n_l_')) {
      if (!lessonsOfBand.has(nid)) lessonsOfBand.set(nid, new Set());
      lessonsOfBand.get(nid).add(m[1]);
    }
  }
  for (const nid of [...lessonsOfBand.keys()].sort()) {
    const ls = [...lessonsOfBand.get(nid)].sort();
    meta.push([nid, 'N', `Notizen ${ls[0]}${ls.length > 1 ? '–' + ls[ls.length - 1] : ''}`, []]);
  }

  const archiveIds = [...ids].filter(k => k.startsWith('a_')).sort();
  for (const aid of archiveIds) {
    const [, g, n] = aid.split('_');
    meta.push([aid, `A_${g}`, `${ARCHIVE_LABELS[g] || g} · ${Number(n)}`, []]);
  }
  return { meta, archiveIds };
}
