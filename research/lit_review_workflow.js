export const meta = {
  name: 'rail-obstacle-lit-review',
  description: 'Iterative literature research (planner -> 4 finders -> grader -> reader) on rail camera/radar obstacle detection, up to 5 rounds or 0.90 confidence per question',
  phases: [
    { title: 'Plan' },
    { title: 'Find' },
    { title: 'Grade' },
    { title: 'Read' },
    { title: 'Write' },
  ],
}

const ROOT = '.'   // repository root (the agents run with it as working directory)
const MAX_ROUNDS = 5
const PER_ROUND_DIRECTIONS = 16
const N_FINDERS = 4
const READ_CAP = 25
const TARGET = 0.90

const CONTEXT = `
ASSIGNMENT CONTEXT (home assignment; do not read or open evaluate.py in ${ROOT}, it is off-limits):
From ~2.5 min of a locomotive ride, report at every camera frame what is on the track ahead, its along-track range and a confidence. Must be causal and plausibly real-time (frame every ~200 ms; CPU acceptable).
Sensors:
- forward camera 1280x720 at ~5 fps, long lens (f ~4655 px, 2.27 m above rails, ~16 deg HFOV): a person is ~10 px tall at 700 m; 1 image row ~25 m at 500 m.
- GNSS/INS.
- forward radar: RANGE ONLY (no angle), already gated to the train's own track; per detection: range, RCS (dBsm), detected_count, track_age, ~every 0.8 s, noisy, clock offset; clutter from infrastructure such as a bridge.
Challenge: detect people/obstacles on the track early (radar sees them from ~1 km; camera can confirm only at shorter range) while avoiding false alarms from infrastructure. Two people stood on the track in this ride.
Done so far: exploration dashboard; camera calibration; pretrained Mask2Former (Mapillary Vistas) rail segmentation finds own rails to ~415 m then stops; track mask is interrupted where people stand.
`

const QUESTIONS = {
  a: 'What is the gold standard (state of the art and established practice) in railway obstacle detection that fuses camera + radar?',
  b: 'What is the gold standard in obstacle detection from a camera alone, with emphasis on railway and long range?',
  c: 'What is the gold standard in object identification/classification from radar alone, especially from range-only or low-resolution radar detections (RCS statistics, tracks, micro-Doppler where relevant)?',
  d: 'Which datasets and pretrained models exist that could be useful for this assignment (rail datasets e.g. RailSem19, OSDaR23, FRSign, RAWPED; rail/obstacle models; small/far-object detectors; radar classification datasets)? For each: link, license, size, sensors and labels, how it helps here.',
}
const QTEXT = Object.entries(QUESTIONS).map(([k, v]) => `${k}. ${v}`).join('\n')
const QK = ['a', 'b', 'c', 'd']

const HONESTY = `HONESTY RULES: only real, verifiable sources. Never invent papers, authors, venues, numbers or links. Every item needs a URL you actually opened or saw in a search result (DOI, arXiv, publisher, official project page, GitHub, HuggingFace, Zenodo...). If unsure an item exists, drop it. Do not write any files. Never open evaluate.py.`

const WEB_TOOLS = `Web tools: use WebSearch (if deferred, load it first with ToolSearch query "select:WebSearch"; use mode "standard", "extended" only when standard is thin). To open pages use WebFetch if you have it; otherwise use the Agent tool with subagent_type "web-fetch" and the full URL plus what to extract. Prefer arXiv abs pages, DOIs, official dataset pages and GitHub READMEs.`

// ---------- schemas ----------
const DIRECTION = {
  type: 'object',
  properties: {
    id: { type: 'string', description: 'short stable slug, e.g. a-fusion-surveys' },
    questions: { type: 'array', items: { type: 'string', enum: QK } },
    topic: { type: 'string' },
    keywords: { type: 'array', items: { type: 'string' }, description: 'search phrases incl. synonyms' },
    venues: { type: 'array', items: { type: 'string' } },
    priority: { type: 'integer', minimum: 1, maximum: 3, description: '1 = highest' },
    rationale: { type: 'string' },
  },
  required: ['id', 'questions', 'topic', 'keywords', 'priority'],
}
const PLAN_SCHEMA = {
  type: 'object',
  properties: {
    directions: { type: 'array', items: DIRECTION, description: 'NEW directions only (not already in the known list)' },
    notes: { type: 'string' },
  },
  required: ['directions'],
}
const CAND = {
  type: 'object',
  properties: {
    title: { type: 'string' },
    url: { type: 'string' },
    year: { type: 'string' },
    venue: { type: 'string' },
    kind: { type: 'string', enum: ['paper', 'survey', 'dataset', 'model', 'code', 'report', 'standard', 'industry', 'other'] },
    claim: { type: 'string', description: 'one line: what it does/claims, with numbers if stated' },
    direction_id: { type: 'string' },
    link_checked: { type: 'boolean', description: 'true if you opened the URL and it resolved to this item' },
  },
  required: ['title', 'url', 'year', 'kind', 'claim', 'direction_id', 'link_checked'],
}
const FIND_SCHEMA = {
  type: 'object',
  properties: {
    candidates: { type: 'array', items: CAND },
    searched_direction_ids: { type: 'array', items: { type: 'string' } },
    queries_run: { type: 'array', items: { type: 'string' } },
    notes: { type: 'string' },
  },
  required: ['candidates', 'searched_direction_ids', 'queries_run'],
}
const GRADE_SCHEMA = {
  type: 'object',
  properties: {
    grades: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          idx: { type: 'integer' },
          a: { type: 'integer', minimum: 0, maximum: 5 },
          b: { type: 'integer', minimum: 0, maximum: 5 },
          c: { type: 'integer', minimum: 0, maximum: 5 },
          d: { type: 'integer', minimum: 0, maximum: 5 },
          assignment: { type: 'integer', minimum: 0, maximum: 5 },
          duplicate_of_idx: { type: 'integer', description: '-1 if not a duplicate of another item in this batch' },
          suspicious: { type: 'boolean', description: 'true if the item looks fabricated or the link/claim mismatch' },
          note: { type: 'string' },
        },
        required: ['idx', 'a', 'b', 'c', 'd', 'assignment', 'duplicate_of_idx', 'suspicious'],
      },
    },
  },
  required: ['grades'],
}
const CONF = {
  type: 'object',
  properties: {
    confidence: { type: 'number', minimum: 0, maximum: 1 },
    coverage_note: { type: 'string' },
    saturation_note: { type: 'string' },
    agreement_note: { type: 'string', description: 'which main claims have >=2 independent sources' },
    remaining_uncertainty: { type: 'string' },
  },
  required: ['confidence', 'coverage_note', 'saturation_note', 'agreement_note', 'remaining_uncertainty'],
}
const READ_SCHEMA = {
  type: 'object',
  properties: {
    item_notes: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          url: { type: 'string' },
          read: { type: 'boolean', description: 'true only if you opened the abstract/page' },
          exists_verified: { type: 'boolean' },
          findings: { type: 'string', description: 'key findings and evidence (methods, ranges, metrics) as stated in the source' },
          supports: { type: 'array', items: { type: 'string', enum: QK } },
        },
        required: ['url', 'read', 'exists_verified', 'findings', 'supports'],
      },
    },
    answers: {
      type: 'object',
      properties: { a: { type: 'string' }, b: { type: 'string' }, c: { type: 'string' }, d: { type: 'string' } },
      required: QK,
      description: 'full updated running answer per question in markdown, with inline [title](url) citations; mark inferences as (inferred)',
    },
    confidence: {
      type: 'object',
      properties: { a: CONF, b: CONF, c: CONF, d: CONF },
      required: QK,
    },
    datasets_models: {
      type: 'array',
      description: 'full updated table for question d',
      items: {
        type: 'object',
        properties: {
          name: { type: 'string' }, url: { type: 'string' }, license: { type: 'string' },
          size: { type: 'string' }, sensors_labels: { type: 'string' }, how_it_helps: { type: 'string' },
          verified: { type: 'boolean' },
        },
        required: ['name', 'url', 'license', 'size', 'sensors_labels', 'how_it_helps', 'verified'],
      },
    },
    followups: {
      type: 'array',
      description: 'search instructions for the next planner round: gaps, cited-by / reference chasing of top items, missing directions',
      items: {
        type: 'object',
        properties: { questions: { type: 'array', items: { type: 'string', enum: QK } }, instruction: { type: 'string' } },
        required: ['questions', 'instruction'],
      },
    },
  },
  required: ['item_notes', 'answers', 'confidence', 'datasets_models', 'followups'],
}

// ---------- state ----------
const directions = []        // all proposed, {..., searched_round}
const seenUrls = new Set()
const sources = []           // kept items with grades + notes
const roundsLog = []
let answers = { a: '', b: '', c: '', d: '' }
let conf = null
let datasets = []
let followups = []
let readQueue = []           // kept-but-unread items carried over

const norm = u => (u || '').trim().toLowerCase().replace(/^https?:\/\//, '').replace(/^www\./, '').replace(/\/+$/, '').replace(/\.pdf$/, '').replace(/arxiv\.org\/pdf\//, 'arxiv.org/abs/').replace(/v\d+$/, '')

const confOf = q => (conf && conf[q] ? conf[q].confidence : 0)
const done = () => conf && QK.every(q => confOf(q) >= TARGET)

for (let round = 1; round <= MAX_ROUNDS; round++) {
  // ---------- Plan ----------
  phase('Plan')
  const known = directions.map(d => `- [${d.searched_round ? 'searched r' + d.searched_round : 'not yet searched'}] ${d.id} (${d.questions.join(',')}): ${d.topic} | kw: ${d.keywords.join('; ')}`).join('\n') || '(none yet)'
  const confSummary = conf ? QK.map(q => `${q}: ${confOf(q).toFixed(2)} — uncertainty: ${conf[q].remaining_uncertainty}`).join('\n') : '(no answers yet)'
  const plan = await agent(
    `You are the PLANNER of round ${round}/${MAX_ROUNDS} of a literature review.\n${CONTEXT}\nQUESTIONS:\n${QTEXT}\n\n` +
    `Known directions so far (do not repeat them):\n${known}\n\nCurrent confidence per question:\n${confSummary}\n\n` +
    `Reader's follow-up instructions from last round:\n${followups.map(f => `- (${f.questions.join(',')}) ${f.instruction}`).join('\n') || '(none)'}\n\n` +
    `Propose NEW search directions (round 1: a broad map of 16-24 directions covering all four questions evenly; later rounds: 6-16 targeted directions that close the gaps and follow-ups above, incl. cited-by/reference chasing of the top items). ` +
    `Each direction: subtopic, concrete keywords and synonyms (e.g. obstacle detection / intrusion detection / foreign object / trespasser / level crossing; range-only radar / FMCW / RCS fluctuation / Swerling / target classification), and venues (IEEE ITSC/IV, T-ITS, Sensors, Remote Sensing, CVPR/ICCV/WACV workshops, arXiv, Shift2Rail/Europe's Rail reports e.g. SMART/SMART2/TAURO/FR8RAIL, standards such as EN 50126/50128/50129, TSI, industry e.g. Rail Vision, Bosch, Siemens Mobility, Alstom, DB Digitale Schiene/sensors4rail, Hitachi; datasets on GitHub/HF/Zenodo). ` +
    `Do not search yourself; just plan. Priority 1 = most important.`,
    { label: `planner r${round}`, phase: 'Plan', schema: PLAN_SCHEMA, effort: 'medium' },
  )
  const fresh = (plan && plan.directions) || []
  const knownIds = new Set(directions.map(d => d.id))
  for (const d of fresh) {
    let id = d.id
    let k = 2
    while (knownIds.has(id)) id = `${d.id}-${k++}`
    knownIds.add(id)
    directions.push({ ...d, id, proposed_round: round, searched_round: 0 })
  }
  // pick unsearched directions, priority first, balanced over questions
  const pending = directions.filter(d => !d.searched_round).sort((x, y) => x.priority - y.priority)
  const chosen = pending.slice(0, PER_ROUND_DIRECTIONS)
  if (pending.length > chosen.length) log(`round ${round}: ${pending.length - chosen.length} directions left in backlog for later rounds`)
  if (!chosen.length) { log(`round ${round}: no directions left to search; stopping`); break }
  log(`round ${round}: ${fresh.length} new directions, searching ${chosen.length}`)

  // ---------- Find ----------
  const slices = Array.from({ length: N_FINDERS }, () => [])
  chosen.forEach((d, i) => slices[i % N_FINDERS].push(d))
  const seenList = [...seenUrls].slice(-300).join('\n')
  const finds = await parallel(slices.filter(s => s.length).map((slice, si) => () => agent(
    `You are PAPER FINDER ${si + 1} in round ${round} of a literature review.\n${CONTEXT}\nQUESTIONS:\n${QTEXT}\n\n` +
    `Your directions:\n${slice.map(d => `- id=${d.id} (questions ${d.questions.join(',')}): ${d.topic}\n  keywords: ${d.keywords.join('; ')}\n  venues: ${(d.venues || []).join('; ')}`).join('\n')}\n\n` +
    `For each direction run several searches (vary synonyms, add venue names, try "survey"/"review"/"dataset"/"github"), and return 4-10 strong candidates per direction: papers (prefer recent surveys and well-cited primary work), datasets, pretrained models, code, reports, standards or industry documents. ` +
    `Open the URL of each candidate (or rely on a search result that clearly shows it) and set link_checked accordingly. Give year, venue and a one-line claim with numbers where stated (detection ranges, accuracy, dataset size).\n` +
    `Skip items already known (URLs below).\nKnown URLs:\n${seenList || '(none)'}\n\n${WEB_TOOLS}\n${HONESTY}`,
    { label: `finder ${si + 1} r${round}`, phase: 'Find', schema: FIND_SCHEMA },
  )))
  const found = finds.filter(Boolean)
  const searchedIds = new Set(found.flatMap(f => f.searched_direction_ids || []))
  for (const d of chosen) if (searchedIds.has(d.id) || found.length) d.searched_round = round
  const queries = found.flatMap(f => f.queries_run || [])

  // dedupe vs seen (code)
  const batch = []
  const batchKeys = new Set()
  for (const c of found.flatMap(f => f.candidates || [])) {
    const key = norm(c.url)
    if (!key || seenUrls.has(key) || batchKeys.has(key)) continue
    batchKeys.add(key)
    batch.push(c)
  }
  log(`round ${round}: ${found.flatMap(f => f.candidates || []).length} candidates, ${batch.length} new after URL dedupe`)

  // ---------- Grade ----------
  let kept = []
  let newHigh = { a: 0, b: 0, c: 0, d: 0 }
  if (batch.length) {
    const g = await agent(
      `You are the RELEVANCE GRADER, round ${round}.\n${CONTEXT}\nQUESTIONS:\n${QTEXT}\n\n` +
      `Score every candidate 0-5 for each question (a,b,c,d) and for usefulness to THIS assignment (range-only rail-gated radar + long-lens camera, people on track, infrastructure false alarms, causal real-time). ` +
      `5 = central/gold-standard or directly reusable; 3 = solidly relevant; 0 = irrelevant. Mark duplicate_of_idx when two items are the same work (e.g. arXiv vs journal version; keep the better one as the original), and suspicious=true if the item looks fabricated or the claim does not fit the title/URL (you may spot-check with WebSearch: ${WEB_TOOLS}). ` +
      `Also judge against items already kept in earlier rounds (titles below) — mark a duplicate of those with duplicate_of_idx = -2.\n` +
      `Already kept: ${sources.map(s => s.title).join(' | ') || '(none)'}\n\nCandidates:\n` +
      batch.map((c, i) => `[${i}] ${c.title} (${c.year}, ${c.venue || '?'}, ${c.kind}) ${c.url}\n    claim: ${c.claim} | link_checked=${c.link_checked}`).join('\n') +
      `\n\n${HONESTY}`,
      { label: `grader r${round}`, phase: 'Grade', schema: GRADE_SCHEMA, effort: 'medium' },
    )
    const grades = new Map(((g && g.grades) || []).map(x => [x.idx, x]))
    batch.forEach((c, i) => {
      seenUrls.add(norm(c.url))
      const gr = grades.get(i)
      if (!gr || gr.suspicious || gr.duplicate_of_idx !== -1) return
      const best = Math.max(gr.a, gr.b, gr.c, gr.d)
      if (best >= 3 && gr.assignment >= 2) {
        kept.push({ ...c, grades: { a: gr.a, b: gr.b, c: gr.c, d: gr.d, assignment: gr.assignment }, grade_note: gr.note || '', round })
        for (const q of QK) if (gr[q] >= 4) newHigh[q]++
      }
    })
    log(`round ${round}: kept ${kept.length}/${batch.length}; new 4-5 items per question: ${QK.map(q => `${q}=${newHigh[q]}`).join(' ')}`)
  }

  // ---------- Read ----------
  const score = s => Math.max(s.grades.a, s.grades.b, s.grades.c, s.grades.d) * 2 + s.grades.assignment
  const toRead = [...readQueue, ...kept].sort((x, y) => score(y) - score(x))
  const readNow = toRead.slice(0, READ_CAP)
  readQueue = toRead.slice(READ_CAP)
  if (readQueue.length) log(`round ${round}: reader cap ${READ_CAP}; ${readQueue.length} kept items carried to next round's reading queue`)

  const totalDirs = directions.length
  const searchedDirs = directions.filter(d => d.searched_round).length
  const coverageByQ = Object.fromEntries(QK.map(q => {
    const ds = directions.filter(d => d.questions.includes(q))
    const s = ds.filter(d => d.searched_round).length
    return [q, ds.length ? s / ds.length : 0]
  }))
  const highTotal = Object.fromEntries(QK.map(q => [q, sources.concat(kept).filter(s => s.grades[q] >= 4).length]))
  const metrics = QK.map(q => `${q}: direction coverage ${(coverageByQ[q] * 100).toFixed(0)}% ; new high-relevance (4-5) items this round ${newHigh[q]} ; total high-relevance items ${highTotal[q]}`).join('\n')

  const r = await agent(
    `You are the READER of round ${round}/${MAX_ROUNDS}.\n${CONTEXT}\nQUESTIONS:\n${QTEXT}\n\n` +
    `Read each item below (abstract plus key sections: method, results, stated ranges/metrics, limitations; for datasets/models: licence, size, sensors, labels, availability). Extract findings and evidence as stated by the source. Then UPDATE the running answer per question (keep what was right, extend, correct). ` +
    `Each answer should state: the gold standard / established practice, key methods, typical performance and ranges, and open problems — with inline [title](url) citations of items actually read (this round or earlier). Mark anything that is your inference as "(inferred)". ` +
    `Also maintain the datasets/models table for d (only real entries; verified=true when you opened the page).\n\n` +
    `Then set CONFIDENCE per question (0-1) that the answer captures the gold standard, justified by: (1) coverage of the planner's direction list (metrics below), (2) saturation: did this round add new high-relevance items, and do cited-by/reference checks of the top items surface anything new (do a few such checks yourself on the top 2-3 items per question), (3) agreement: are main claims backed by >=2 independent sources (surveys count), (4) a stated reason for remaining uncertainty. Be calibrated and strict: >=0.90 only when the direction list is mostly covered, the last round added few or no new 4-5 items for that question, and main claims have >=2 independent sources.\n` +
    `Finally write follow-up search instructions for the next planner (gaps, specific papers to chase via cited-by/references, missing directions). Leave empty for a question only if it is saturated.\n\n` +
    `METRICS:\noverall direction coverage ${searchedDirs}/${totalDirs}\n${metrics}\n\n` +
    `PREVIOUS ANSWERS:\n${QK.map(q => `### ${q}\n${answers[q] || '(empty)'}`).join('\n\n')}\n\n` +
    `PREVIOUS DATASETS/MODELS TABLE:\n${JSON.stringify(datasets)}\n\n` +
    `ITEMS TO READ THIS ROUND:\n` + readNow.map((s, i) => `[${i}] ${s.title} (${s.year}, ${s.venue || '?'}) ${s.url}\n    grades a${s.grades.a} b${s.grades.b} c${s.grades.c} d${s.grades.d} asg${s.grades.assignment} | claim: ${s.claim}`).join('\n') +
    `\n\n${WEB_TOOLS}\n${HONESTY}`,
    { label: `reader r${round}`, phase: 'Read', schema: READ_SCHEMA },
  )

  if (r) {
    answers = r.answers
    conf = r.confidence
    datasets = r.datasets_models
    followups = r.followups || []
    const notes = new Map((r.item_notes || []).map(n => [norm(n.url), n]))
    for (const s of readNow) {
      const n = notes.get(norm(s.url))
      sources.push({ ...s, read: n ? n.read : false, exists_verified: n ? n.exists_verified : false, findings: n ? n.findings : '', supports: n ? n.supports : QK.filter(q => s.grades[q] >= 3) })
    }
    // soft saturation gate, applied in code
    for (const q of QK) {
      if (conf[q].confidence >= TARGET && (newHigh[q] > 2 || coverageByQ[q] < 0.8)) {
        log(`round ${round}: capping ${q} confidence ${conf[q].confidence} -> 0.89 (new high items ${newHigh[q]}, coverage ${(coverageByQ[q] * 100).toFixed(0)}%)`)
        conf[q] = { ...conf[q], confidence: 0.89, remaining_uncertainty: conf[q].remaining_uncertainty + ` [capped by workflow gate: ${newHigh[q]} new 4-5 items this round, coverage ${(coverageByQ[q] * 100).toFixed(0)}%]` }
      }
    }
  } else {
    for (const s of readNow) sources.push({ ...s, read: false, exists_verified: false, findings: '', supports: QK.filter(q => s.grades[q] >= 3) })
    log(`round ${round}: reader failed; answers unchanged`)
  }

  roundsLog.push({
    round,
    directions_proposed: fresh.map(d => ({ id: d.id, questions: d.questions, topic: d.topic, keywords: d.keywords })),
    directions_searched: chosen.map(d => d.id),
    backlog: directions.filter(d => !d.searched_round).map(d => d.id),
    queries_run: queries,
    candidates_found: found.flatMap(f => f.candidates || []).length,
    new_after_dedupe: batch.length,
    kept: kept.map(k => ({ title: k.title, url: k.url, grades: k.grades })),
    read_this_round: readNow.length,
    carried_to_next: readQueue.length,
    new_high_by_q: newHigh,
    coverage_by_q: coverageByQ,
    confidence: conf ? Object.fromEntries(QK.map(q => [q, confOf(q)])) : null,
    confidence_justification: conf,
  })
  log(`round ${round} confidence: ${QK.map(q => `${q}=${confOf(q).toFixed(2)}`).join(' ')}`)
  if (done()) { log(`all questions >= ${TARGET} after round ${round}`); break }
}

const stopReason = done() ? `All questions reached confidence >= ${TARGET}.` : `Stopped at round cap (${MAX_ROUNDS}) or exhausted directions; questions below ${TARGET}: ${QK.filter(q => confOf(q) < TARGET).join(', ')}.`

// ---------- Write ----------
phase('Write')
const state = { stopReason, answers, confidence: conf, datasets_models: datasets, sources, rounds: roundsLog, directions, unread_queue: readQueue }

await parallel([
  () => agent(
    `Write the file ${ROOT}\\research\\literature_review.md (create the research folder if needed; write NO other files). It is a literature review for this assignment:\n${CONTEXT}\nQUESTIONS:\n${QTEXT}\n\n` +
    `Structure: title; short method section (iterative multi-agent workflow: planner -> 4 paper finders -> relevance grader -> reader, ${roundsLog.length} rounds; stop reason: ${stopReason}; note that evaluate.py was not used); one section per question a-d with the answer (gold standard, key methods, typical performance and ranges), main sources with links, and the final confidence with its justification (coverage, saturation, agreement, remaining uncertainty); a datasets/models table for d (columns: name, link, licence, size, sensors & labels, how it helps here); a section "What this means for our assignment" with concrete, prioritized recommendations for radar-track classification, camera confirmation of radar cues, long-range small-object detection and reuse of datasets/models — each grounded in cited sources, inferences marked "(inferred)"; and a short limitations section. ` +
    `Cite ONLY sources from the state below that have read=true (or entries in the datasets table with verified=true). Do not add any source not in the state. Keep it dense and factual; aim for roughly 2500-4500 words.\n\nSTATE (JSON):\n${JSON.stringify({ stopReason, answers, confidence: conf, datasets_models: datasets, sources: sources.map(s => ({ title: s.title, url: s.url, year: s.year, venue: s.venue, kind: s.kind, read: s.read, exists_verified: s.exists_verified, findings: s.findings, supports: s.supports, grades: s.grades })) })}`,
    { label: 'writer: literature_review.md', phase: 'Write' },
  ),
  () => agent(
    `Write two files and NO others (create ${ROOT}\\research if needed):\n` +
    `1) ${ROOT}\\research\\sources.json — exactly this JSON (pretty-printed, 2-space indent; do not change values, do not add items):\n${JSON.stringify({ generated_by: 'rail-obstacle-lit-review workflow', stop_reason: stopReason, keep_rule: 'max question grade >= 3 and assignment grade >= 2, not duplicate, not suspicious', items: sources.map(s => ({ title: s.title, url: s.url, year: s.year, venue: s.venue || '', kind: s.kind, round_found: s.round, direction_id: s.direction_id, grades: s.grades, supports: s.supports, read: s.read, exists_verified: s.exists_verified, link_checked_by_finder: s.link_checked, claim: s.claim, findings: s.findings })), kept_but_unread: readQueue.map(s => ({ title: s.title, url: s.url, grades: s.grades })) })}\n\n` +
    `2) ${ROOT}\\research\\rounds.md — a readable markdown log, one section per round: directions proposed (id, questions, topic), directions searched, backlog, number of queries run (and list them compactly), candidates found / new after dedupe / kept (with a table of kept items: title, link, grades a/b/c/d/assignment), items read, items carried over, new high-relevance (4-5) items per question, direction coverage per question, and confidence per question with the reader's justification (coverage, saturation, agreement, remaining uncertainty). End with the stop reason. Use only this data:\n${JSON.stringify({ stopReason, rounds: roundsLog })}`,
    { label: 'writer: sources.json + rounds.md', phase: 'Write', effort: 'low' },
  ),
])

return { stopReason, rounds: roundsLog.length, confidence: conf ? Object.fromEntries(QK.map(q => [q, confOf(q)])) : null, sources: sources.length, read: sources.filter(s => s.read).length, unread: readQueue.length }
