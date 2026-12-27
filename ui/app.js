import { locale, setLocale, bi, pair, label, casName } from './locale.js'
const $ = (s) => document.querySelector(s),
  $$ = (s) => [...document.querySelectorAll(s)]
const box = $('#modal'),
  main = $('#main')
const esc = (s) =>
  String(s ?? '').replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]
  )
const icon = (n, w = 17) =>
  `<svg class="i" width="${w}" height="${w}" aria-hidden="true"><use href="symbols.svg#${n}"/></svg>`
const fmt = (n) => Number(n).toLocaleString('en-US')
let kinds, tiers, status, source
function localize() {
  kinds = {
    auto: bi('自动识别', 'Auto'),
    article: bi('研究论文', 'Research'),
    review: bi('综述论文', 'Review article'),
    meta: bi('系统综述 / Meta 分析', 'Systematic review / Meta'),
    method: bi('方法论文', 'Methods'),
    qualitative: bi('质性与人文', 'Qualitative & humanities'),
    theory: bi('理论与证明', 'Theory & proof'),
    case: bi('病例报告', 'Case report'),
    short: bi('短篇通讯', 'Short report'),
  }
  tiers = {
    target: bi('主投', 'Target'),
    reach: bi('冲刺', 'Reach'),
    backup: bi('备选', 'Backup'),
    check: bi('待核对', 'Check'),
    unknown: bi('信息不足', 'Unrated'),
  }
  status = {
    planned: bi('计划投稿', 'Planned'),
    sent: bi('已投稿', 'Submitted'),
    review: bi('外审中', 'In review'),
    revision: bi('修回中', 'Revision'),
    desk: bi('编辑拒稿', 'Desk rejection'),
    rejected: bi('外审拒稿', 'Rejected after review'),
    accepted: bi('已录用', 'Accepted'),
    withdrawn: bi('已撤稿', 'Withdrawn'),
  }

  source = bi(
    '中科院期刊分区表 · JCR © Clarivate · ShowJCR 镜像，仅供个人参考。',
    'CAS & JCR © Clarivate via ShowJCR mirror. For personal reference only.'
  )
}
const docs = ['title', 'abstract', 'keywords', 'kind']
const blank = () => ({ title: '', abstract: '', keywords: '', kind: 'auto', learn: true, override: {} })
const library = () => ({ page: 0, sort: 'name', index: '' })
const initial = () => ({ page: 0, sort: 'fit', index: '' })
let key = location.hash.slice(1),
  examples,
  meta,
  state,
  view = 'match',
  draft,
  sent,
  isExample = true,
  lastExample = true,
  dirty = false
let result,
  match,
  filters,
  browse = library(),
  starFilters = { page: 0, sort: 'fit' },
  picked = [],
  reqNo = 0,
  timer,
  textTimer,
  back = null
let detailId = '',
  busy = false
const filter = () => (view === 'match' ? filters : view === 'stars' ? starFilters : browse)
const docCopy = (s) => JSON.parse(JSON.stringify(s))
let tree = {},
  branch = '',
  query = '',
  mapLimit = 60
const children = (k) => Object.keys(tree).filter((key) => tree[key][2] === k)
const subj = (k) => (tree[k] ? bi(tree[k][1], tree[k][0], ' · ') : '')
const categoryLabel = (text) => {
  const zh = meta.categoryLabels[text]
  if (zh) return bi(zh, text, ' · ')
  const ab = text?.match(/^([A-Z][^一-龥]+?)\s+([一-龥].*)$/)
  return ab ? bi(ab[2], ab[1], ' · ') : text
}
const subjectPair = (k) => (tree[k] ? pair(esc(tree[k][1]), esc(tree[k][0])) : '')
const subkey = (tid) => tree[tid]?.[2]
const ancestors = (key) => (key && tree[key] ? [...ancestors(subkey(key)), key] : [])
const fieldOf = (tid) => ancestors(tid).find((k) => k[0] === 'F')
function languageSwitch() {
  return `<div class="language" aria-label="界面语言 / Interface language">${[
    ['dual', '双语'],
    ['zh', '中'],
    ['en', 'EN'],
  ]
    .map(
      ([k, txt]) =>
        `<button data-act="locale" title="${k === 'dual' ? '中英并列 / Bilingual' : k === 'en' ? 'English' : '中文'}" aria-pressed="${locale === k}" data-value="${k}">${txt}</button>`
    )
    .join('')}</div>`
}
function renderAtlas() {
  main.innerHTML = `<section class="atlas"><div class="pagebar"><div><h1>${bi('学科地图', 'Subject explorer')}</h1><p>${bi('按学科浏览期刊，或将选中的方向用于当前稿件。', 'Browse journals by subject or narrow your current match.')}</p></div>${btn('allSubjects', bi('全部学科', 'All subjects'), 'rotate-ccw')}</div>
 <div class="atlasIntro card"><div>${[
   ['4', '领域', 'Domains'],
   [meta.fieldCount, '学科', 'Fields'],
   [meta.subCount, '子学科', 'Subfields'],
   [fmt(meta.topicCount), '研究主题', 'Topics'],
 ]
   .map(([v, z, e]) => `<div><strong>${v}</strong>${pair(z, e)}</div>`)
   .join(
     ''
   )}</div><div class="searchline">${icon('search', 19)}<input id="atlasSearch" type="search" autocomplete="off" value="${esc(query)}" placeholder="${bi('搜索全部学科与主题', 'Find a field or topic')}"></div></div><div id="atlasResults"></div>
 <p class="fine">${bi('OpenAlex 学科体系。主题中文名为辅助译名，可能有误。数字为期刊关联数，跨学科期刊可重复出现。', 'OpenAlex taxonomy. Chinese topic labels are machine-assisted and may contain errors. Journal counts overlap across subjects.')}</p></section>`
  atlasResults()
}
function atlasResults() {
  const box = $('#atlasResults')
  const q = query.toLowerCase().trim()
  const levels = {
    D: bi('领域', 'Domain'),
    F: bi('学科', 'Field'),
    S: bi('子学科', 'Subfield'),
    T: bi('主题', 'Topic'),
  }
  const hits = q
    ? Object.keys(tree)
        .filter(
          (k) => tree[k][0].toLowerCase().includes(q) || tree[k][1].includes(q) || k.toLowerCase() === q
        )
        .sort(
          (a, b) =>
            Number(![tree[a][0].toLowerCase(), tree[a][1]].includes(q)) -
              Number(![tree[b][0].toLowerCase(), tree[b][1]].includes(q)) ||
            'DFST'.indexOf(a[0]) - 'DFST'.indexOf(b[0])
        )
    : children(branch)
  const active = !q && branch
  const lines = hits
    .slice(0, mapLimit)
    .map(
      (k) =>
        `<button data-act="branch" data-id="${k}" class="branch"><div>${q ? `<small>${levels[k[0]]} · ${esc(subj(subkey(k)))}</small>` : ''}${subjectPair(k)}</div><span>${fmt(tree[k][3])} ${icon('chevron-right', 15)}</span></button>`
    )
    .join('')
  const nearby = tree[branch]?.[4] || []
  const paths = ancestors(branch)
  const isProxy = ['S1502', 'S3614'].includes(branch)
  box.innerHTML = `<div class="crumbs"><button data-act="allSubjects">${bi('全部', 'All')}</button>${q ? ` ${icon('chevron-right')} ${hits.length} ${bi('个结果', 'results')}` : paths.map((k) => ` ${icon('chevron-right', 15)} <button data-act="branch" data-id="${k}">${esc(subj(k))}</button>`).join('')}</div>
 ${active ? `<div class="selectedSubject card"><div><h2>${subjectPair(branch)}</h2><p>${fmt(tree[branch][3])} ${bi('本关联期刊', 'linked journals')}${isProxy ? ' · ' + bi('无直属主题，按相近主题列举', 'No direct topics. Related topics are used here.') : ''}${!tree[branch][3] ? ' · ' + bi('暂无直接记录，可尝试上级学科', 'No direct links. Try the parent subfield.') : ''}</p></div><div class="buttons">${btn('study', bi('查看期刊', 'Journals'), 'library-big', 'btn primary', tree[branch][3] ? '' : 'disabled')}${sent ? btn('studyMatch', bi('筛选当前匹配', 'Filter match'), 'compass', 'btn', tree[branch][3] ? '' : 'disabled') : ''}</div></div>` : ''}
 ${active && nearby.length ? `<h3>${bi('相关主题', 'Related topics')}</h3><div class="atlasList">${nearby.map((k) => `<button class="branch" data-act="branch" data-id="${k}"><div>${subjectPair(k)}</div><span>${fmt(tree[k][3])}${icon('chevron-right', 15)}</span></button>`).join('')}</div>` : ''}
 ${
   !q && !branch
     ? `<div class="domains">${children('')
         .sort()
         .map(
           (k) =>
             `<article class="card"><button data-act="branch" data-id="${k}" class="domain">${icon({ D1: 'activity', D2: 'book-open-text', D3: 'circuit-board', D4: 'brain' }[k], 23)}${subjectPair(k)}${icon('chevron-right', 16)}</button>${children(
               k
             )
               .map(
                 (f) =>
                   `<button class="branch" data-act="branch" data-id="${f}"><div>${subjectPair(f)}</div><span>${icon('chevron-right', 15)}</span></button>`
               )
               .join('')}</article>`
         )
         .join('')}</div>`
     : `<div class="atlasList">${lines}</div>${q && !hits.length ? `<p class="empty">${bi('试试更短的词或英文缩写的全称', 'Try a shorter term or spell out an abbreviation.')}</p>` : ''}${hits.length > mapLimit ? btn('moreSubjects', bi('查看更多', 'Show more'), 'chevron-down') : ''}`
 }`
}
function subjectChip(f) {
  return f.subject
    ? `<div class="subjectChip">${icon('book-open', 16)}<button data-act="openSubject" data-id="${esc(f.subject)}">${esc(subj(f.subject))}</button>${ico('removeSubject', 'x', bi('移除学科', 'Remove subject'))}</div>`
    : ''
}
function demo(item, choice = locale) {
  if (choice !== 'dual') return { ...item[choice] }
  return Object.fromEntries(
    ['title', 'abstract', 'keywords'].map((k) => [
      k,
      item.zh[k] + (k === 'keywords' ? '; ' : '\n') + item.en[k],
    ])
  )
}
function displayName(r) {
  const alts = r.aliases || [],
    han = /[一-龥]/
  const cn = han.test(r.name) ? r.name : alts.find((v) => han.test(v))
  const en =
    [r.name, ...alts].find(
      (v) =>
        !han.test(v) &&
        /\b(journal|review|research|transactions|medicine|management|health|world|university|studies|science|international|chinese|education|technology|engineering|bulletin|transport|transit|letters|proceedings)\b/i.test(
          v
        )
    ) || (!han.test(r.name) ? r.name : alts.find((v) => /[a-z]{3}/i.test(v) && !han.test(v)))
  if (!cn || !en) return esc(r.name)
  return locale === 'dual' ? esc(cn) + '<span class="otherName">' + esc(en) + '</span>' : esc(bi(cn, en))
}
function recordLanguage(r) {
  const [en, zh] = r.langs || []
  const cn = locale === 'en' ? 'ZH' : '中'
  return en >= 3 && zh >= 3 ? cn + ' / EN' : en >= 3 ? 'EN' : zh >= 3 ? cn : ''
}
function lengthText(txt) {
  const cn = (txt.match(/[一-龥]/g) || []).length
  const en = (txt.match(/[a-zA-Z0-9]+(?:[-’'][a-zA-Z0-9]+)*/g) || []).length
  return [
    cn ? cn + (locale === 'en' ? ' chars' : ' 字') : '',
    en || !cn ? en + (locale === 'zh' ? ' 词' : ' words') : '',
  ]
    .filter(Boolean)
    .join(' · ')
}

const lightTag = (txt, cls = '') => `<span class="tag ${cls}">${esc(txt)}</span>`
const btn = (action, text, i = '', cl = 'btn', attrs = '') =>
  `<button class="${cl}" data-act="${action}" ${attrs}>${i ? icon(i) : ''}${text}</button>`
const ico = (act, i, title, attr = '', cl = 'iconbtn') =>
  btn(act, '', i, cl, `title="${esc(title)}" aria-label="${esc(title)}" ${attr}`)
const option = (v, t, sel) =>
  `<option value="${esc(v)}" ${String(sel) === String(v) ? 'selected' : ''}>${esc(t)}</option>`
const select = (name, vals, val, cl = '') =>
  `<div class="select ${cl}"><select name="${name}" id="${name}">${Object.entries(vals)
    .map(([k, t]) => option(k, t, val))
    .join('')}</select>${icon('chevron-down', 15)}</div>`
const field = (s, inner) => `<label class="group"><span>${s}</span>${inner}</label>`
const textInput = (id, value = '', placeholder = '', t = 'text') =>
  `<input type="${t}" id="${id}" name="${id}" value="${esc(value)}" placeholder="${esc(placeholder)}" ${t === 'number' ? 'min="0" step="any"' : ''}>`
const listValues = (all, items) => Object.fromEntries([['', all], ...items.map((v) => [v, v])])
function notify(msg, wait = 2800) {
  clearTimeout(timer)
  const toast = $('#toast')
  const place = box.open ? box : document.body
  if (toast.parentNode !== place) place.append(toast)
  $('#toast').textContent = msg
  $('#toast').className = 'visible'
  timer = setTimeout(() => ($('#toast').className = ''), wait)
}
async function api(route, data = {}, file = null) {
  const headers = { 'X-Pilot-Key': key }
  if (file) {
    headers['X-File-Type'] = file.name.split('.').pop()
    if (file.size > 25 * 1024 * 1024) throw Error(bi('文件不能超过 25 MB', '25 MB maximum'))
  } else headers['Content-Type'] = 'application/json'
  let response
  try {
    response = await fetch('/api/' + route, { method: 'POST', headers, body: file || JSON.stringify(data) })
  } catch {
    throw Error(bi('无法连接本地服务，请重新打开应用', 'Reopen the app to reconnect to the local service.'))
  }
  const obj = await response.json()
  if (!response.ok) throw Error(obj.error || bi('操作未完成', 'Action failed'))
  return obj
}
function warn(err) {
  notify(label(err.message) || String(err), 4800)
}
function setNav() {
  const tabs = [
    ['match', 'compass', pair('选刊', 'Match')],
    ['atlas', 'book-open', pair('学科', 'Subjects')],
    ['library', 'library-big', pair('期刊库', 'Journals')],
    ['stars', 'bookmark', pair('收藏', 'Saved')],
    ['history', 'notebook-pen', pair('记录', 'Submissions')],
  ]
  $('#bar').innerHTML =
    `<button class="brand" data-view="match" aria-label="JournalPilot"><img src="logo.svg" alt=""><strong>刊向</strong><span>JournalPilot</span></button>
  <nav>${tabs.map(([v, i, t]) => `<button class="nav ${v === view ? 'active' : ''}" data-view="${v}">${icon(i, 18)}${t}${v === 'stars' && state.stars.length ? `<small>${state.stars.length}</small>` : ''}</button>`).join('')}</nav>
  <div class="navtail"><span class="online"><b></b>${bi('本地', 'Local')}</span>${languageSwitch()}${btn('data', pair('数据', 'Data'), 'database', 'textbtn')}${ico('help', 'circle-help', bi('使用说明', 'Help'))}</div>`
}
function moveToast() {
  if (box.querySelector('#toast')) document.body.append($('#toast'))
}
function close() {
  moveToast()
  box.close()
  box.innerHTML = ''
  back = null
}
function modal(title, html, footer = '', cls = '', returnTo = null) {
  moveToast()
  back = returnTo
  box.className = cls
  box.innerHTML = `<div class="modalHead">${returnTo ? ico('back', 'arrow-left', bi('返回', 'Back')) : ''}<h2>${title}</h2>${ico('close', 'x', bi('关闭', 'Close'))}</div><div class="modalScroll">${html}</div>${footer ? `<div class="modalFoot">${footer}</div>` : ''}`
  if (!box.open) box.showModal()
  box.querySelector('.modalScroll').scrollTop = 0
}
function ask(title, description, onYes, positive = bi('确定', 'Confirm')) {
  modal(
    esc(title),
    `<p class="explain">${esc(description)}</p>`,
    btn('close', bi('取消', 'Cancel')) + btn('confirm', esc(positive), '', 'btn primary'),
    'compact'
  )
  box.querySelector('[data-act=confirm]').onclick = () => {
    close()
    Promise.resolve(onYes()).catch(warn)
  }
}
function external(url, label) {
  try {
    const u = new URL(url)
    if (!['http:', 'https:'].includes(u.protocol)) return ''
    return `<a target="_blank" rel="noopener noreferrer" href="${esc(u.href)}">${esc(label)}${icon('arrow-up-right', 14)}</a>`
  } catch {
    return ''
  }
}
function tagTier(tier) {
  return tier
    ? `<span class="tag ${tier}">${{ target: pair('主投', 'Target'), reach: pair('冲刺', 'Reach'), backup: pair('备选', 'Backup'), check: pair('核对', 'Check'), unknown: pair('待定', 'Unrated') }[tier]}</span>`
    : '—'
}
function getInput() {
  if (view === 'match' && $('#title')) {
    for (let k of docs) draft[k] = $('#' + k).value.trim()
  }
}
function detachExample(active) {
  if (!isExample) return
  for (const k of ['title', 'abstract', 'keywords']) {
    if (k !== active) $('#' + k).value = ''
  }
  $('#kwlist').innerHTML = ''
  $('#newkw').placeholder = bi('输入后按回车', 'Enter keywords')
  $('#kind').value = 'auto'
  $('#wc').textContent = lengthText($('#abstract').value)
  draft = { ...blank(), references: draft.references || {} }
  notify(bi('已清除其余示例内容，请继续填写自己的稿件', 'Sample cleared. Enter your manuscript.'))
}
function markChanged() {
  reqNo++
  dirty = true
  isExample = false
  draft.override = {}
  if ($('#leftMark')) $('#leftMark').textContent = bi('未匹配', 'Unmatched')
  if ($('#matchBtn')) $('#matchBtn').innerHTML = icon('sparkles', 18) + bi('开始匹配', 'Find journals')
  if ($('#change')) $('#change').hidden = false
}
function kwHtml() {
  return draft.keywords
    .split(/[,;，；、\n]/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map(
      (t, i) =>
        `<span>${esc(t)}<button type="button" data-act="delKw" data-k="${i}" aria-label="${bi('移除关键词', 'Remove keyword')}">${icon('x', 12)}</button></span>`
    )
    .join('')
}
// Raw references are discarded after preview. Saved drafts only retain selected IDs and counts.
let quickCompare = new Map()
function evidenceButton(r) {
  const n = r.related?.length || 0
  const label = n ? bi('相近题名', 'Similar titles') + ' ' + n : bi('推荐依据', 'Why this journal')
  const refs = r.cited ? `<span class="refFlag">${bi('引用', 'Cited')} × ${r.cited}</span>` : ''
  return `<div class="proofLine"><button class="proofLink ${n ? 'hasProof' : ''}" data-act="proof" data-id="${esc(r.id)}">${icon(n ? 'book-open' : 'circle-help', 13)}${label}</button>${refs}</div>`
}
function supportingPapers(r) {
  const hits = r.related || []
  return `<div class="proofBlock">
    ${r.cited ? `<p class="citationLine">${icon('book-check', 16)} ${bi('本稿参考文献中识别到', 'Your references include')} ${r.cited} ${bi('条，排序加', 'entries. Ranking adjustment')} +${r.citationBoost}</p>` : ''}
    ${r.venueMatch ? `<p class="note">${bi('刊名与稿件语义相近。', 'The journal name is semantically close to the manuscript.')}</p>` : ''}
    ${
      hits
        .map(
          (p) => `<article class="proofPaper">
      <div><strong>${esc(p.year)}</strong><small>${p.semantic ? bi('语义相关', 'Semantic match') : bi('关键词相关', 'Keyword match')}</small></div>
      ${external(p.doi, p.title)}
      ${p.shared.length ? `<div class="proofWords">${p.shared.map((k) => `<span>${esc(k)}</span>`).join('')}</div>` : ''}
      <small class="doi">${esc(p.doi.replace('https://doi.org/', 'DOI '))}</small>
    </article>`
        )
        .join('') ||
      `<p class="note">${r.sampleCount ? bi('本地样本没有检出足够相近的题名。', 'No close title surfaced in this sample.') : bi('本地题名索引暂未覆盖该刊。', 'This journal is outside the local title index.')} ${bi('请核对期刊主页和近期目录。', 'Check the journal website and recent issues.')}</p>`
    }
    ${hits.length ? `<p class="note">${bi('每刊最多展示 4 篇。样本覆盖有限，点击论文题名可联网核对 DOI。', 'Up to four examples per journal. Coverage varies. Select a title to verify its DOI online.')}</p>` : ''}
    </div>`
}
async function copyReason(id) {
  const r = result.rows.find((row) => row.id === id)
  if (!r) return
  const topics = (r.evidence || []).map(subj).filter(Boolean)
  const samples = (r.related || []).slice(0, 3)
  const lines = [
    [r.name, 'ISSN ' + r.id, 'JournalPilot ' + meta.version].join(' · '),
    lastExample ? bi('虚构稿件示例', 'Fictional example') : '',
    topics.length ? [bi('共同研究主题', 'Shared topics'), ...topics].join(' · ') : '',
    samples.length
      ? bi('本地抽样中可核对的相关论文', 'Related papers in the local sample')
      : bi('本地样本未检出相近题名。', 'No close title surfaced in this sample.'),
    ...samples.map((p) => [p.year, p.title, p.doi].join(' · ')),
    bi(
      '请核对征稿范围、文章类型与近期目录。匹配结果不能预测录用。',
      'Check the scope, article types and recent issues. Fit does not predict acceptance.'
    ),
  ]
  const summary = lines.filter(Boolean).join('\n')
  const original = box.querySelector('[data-act="copyReason"]')
  try {
    await navigator.clipboard.writeText(summary)
    notify(bi('已复制选刊依据', 'Copied journal rationale'))
  } catch {
    if (!original?.isConnected) return
    modal(
      bi('手动复制选刊依据', 'Copy rationale manually'),
      `<textarea id="copyText" rows="12" readonly>${esc(summary)}</textarea>`,
      btn('back', bi('返回', 'Back')),
      '',
      () => proof(id)
    )
    $('#copyText').select()
  }
}
function proof(id) {
  const r = result.rows.find((r) => r.id === id)
  if (!r) return
  const terms = r.terms || []
  const topics = r.evidence || []
  modal(
    bi('推荐依据', 'Why this journal'),
    `<div class="proofHead">${cover(r, true)}<div><h2>${displayName(r)}</h2><small>${bi('匹配分', 'Fit')} ${r.fit} / 100　 ·　 ISSN ${esc(r.id)}</small></div></div>
     ${
       topics.length
         ? `<h3>${bi('共同研究主题', 'Shared topics')}</h3>
       <div class="proofTopic">${topics.map((t) => `<div>${subjectPair(t)}</div>`).join('')}</div>`
         : ''
     }
     ${terms.length ? `<div class="proofWords">${terms.map((w) => `<span>${esc(w)}</span>`).join('')}</div>` : ''}
     <h3>${bi('相近论文题名', 'Similar paper titles')}</h3>
     ${supportingPapers(r)}
     <h3>${bi('投稿前核对', 'Before submitting')}</h3><p>${explanation(r)}</p>
     ${r.review ? `<p class="notice">${bi('请核对是否只接受邀稿。', 'Check whether this journal requires an invitation.')}</p>` : ''}
     <p class="note">${bi('匹配分反映选题接近度，不能当作录用概率。', 'Fit measures relevance. It does not predict acceptance.')}</p>`,
    btn('copyReason', bi('复制依据', 'Copy rationale'), 'copy', 'btn', `data-id="${esc(id)}"`) +
      btn('fullFromProof', bi('期刊详情', 'Full profile'), 'book-open', 'btn primary', `data-id="${esc(id)}"`)
  )
}
function selectionTools() {
  const selected = Array.from(
    quickCompare,
    ([id, name]) =>
      `<button data-act="quickRemove" data-id="${esc(id)}" aria-label="${bi('移除', 'Remove')} ${esc(name)}"><span>${esc(name)}</span>${icon('x', 12)}</button>`
  ).join('')
  return `<div class="proofActions">
    <button class="proofToggle ${filters.relatedOnly ? 'on' : ''}" data-act="relatedOnly" aria-pressed="${!!filters.relatedOnly}">
      ${icon(filters.relatedOnly ? 'check' : 'book-open', 15)}
      ${bi('有相近题名', 'With similar titles')} <b>${result.summary.withEvidence}</b>
    </button>
    ${btn('compare', bi('对比', 'Compare') + ` ${quickCompare.size}/4`, 'columns-3', 'proofCompare', quickCompare.size < 2 ? 'disabled' : '')}
  </div>${selected ? `<div class="quickTags">${selected}</div>` : ''}`
}
function referencesPanel() {
  getInput()
  const n = Object.keys(draft.references || {}).length
  modal(
    bi('参考文献辅助选刊', 'Use your references'),
    `<p>${bi('粘贴 RIS 或 BibTeX 记录，也可每行填入一个完整刊名、ISSN 或 DOI。可从文献管理器导出。', 'Paste RIS or BibTeX, or enter one full journal name, ISSN or DOI per line.')}</p>
     <div class="refInput"><label>${icon('file-up', 16)} ${bi('选择文件', 'Choose file')} <input id="refFile" type="file" accept=".ris,.bib,.bibtex,.txt"></label>
     <textarea id="refText" rows="7" maxlength="160000" spellcheck="false" placeholder="Food Chemistry&#10;0308-8146&#10;..."></textarea></div>
     <p class="note">${bi('最多 500 条，仅在本机核对。DOI 仅查本地缓存。请在下一步确认结果。保存草稿时只记期刊编号和次数。', 'Up to 500 entries. DOIs are resolved only within the local cache. Only journal IDs and counts are kept in saved drafts.')}</p>
     ${n ? `<p>${bi('已应用的期刊数，下次应用将替换当前列表', 'Journals in use. Applying a new list replaces them')} · ${n}</p>` : ''}`,
    (n ? btn('clearRefs', bi('清除', 'Clear'), 'trash-2', 'textbtn') : '') +
      btn('previewRefs', bi('核对文献', 'Check references'), 'book-check', 'btn primary')
  )
}
async function previewRefs() {
  const field = $('#refText')
  if (!field?.value.trim()) return notify(bi('请先输入参考文献', 'Enter your references first.'))
  const before = field.value
  const d = await api('references', { text: before })
  if ($('#refText') !== field || before !== field.value) return
  const stats = [
    [d.matched, bi('已识别', 'Matched')],
    [d.skipped, bi('未采用', 'Skipped')],
    [d.duplicates, bi('重复', 'Duplicates')],
  ]
  modal(
    bi('确认引用来源', 'Confirm cited journals'),
    `<div class="refStats">${stats.map(([v, t]) => `<div><strong>${v}</strong><small>${t}</small></div>`).join('')}</div>
    <p>${bi('勾选要参考的期刊。只调整已有候选的顺序，每刊最多加 5 分。不会改变匹配分或分区。', 'Select journals to use. Only existing candidates get a ranking adjustment of up to 5 points. Fit and quartiles stay unchanged.')}</p>
    ${d.conflicts ? `<p class="notice">${bi('已跳过标识冲突的记录', 'Conflicting records skipped')} · ${d.conflicts}</p>` : ''}
    ${
      d.rows
        .map(
          (r) =>
            `<label class="refChoice"><input type="checkbox" checked data-reference="${esc(r.id)}" value="${r.count}"><span>${esc(r.name)}<small>ISSN ${esc(r.id)}</small></span><b>× ${r.count}</b></label>`
        )
        .join('') ||
      `<p class="note">${bi('没有识别出期刊，请检查完整刊名或 ISSN。', 'No journal matched. Try full journal names or ISSNs.')}</p>`
    }`,
    btn('back', bi('返回修改', 'Edit list')) +
      btn('applyRefs', bi('应用', 'Apply'), 'check', 'btn primary', d.rows.length ? '' : 'disabled'),
    '',
    () => {
      referencesPanel()
      $('#refText').value = before
    }
  )
}
async function setReferences(refs) {
  close()
  changeKw()
  getInput()
  draft.references = refs
  if (!Object.keys(refs).length && filters.sort === 'cited') filters.sort = 'fit'
  reqNo++
  quickCompare.clear()
  dirty = true
  renderView()
  if (draft.title || draft.abstract || draft.keywords) await run()
}

function form() {
  return `<aside class="card formcard">
  <div class="formhead"><h2>${icon('file-text', 20)}${bi('稿件', 'Manuscript')}</h2><div>${btn('examples', `${bi('示例', 'Samples')} ${icon('chevron-down', 14)}`, '', 'textbtn blue')}${ico('clear', 'trash-2', bi('清空稿件', 'Clear manuscript'))}</div></div>
  <button class="upload" id="drop" data-act="upload">
    <span class="upIcon">${icon('cloud-upload', 26)}</span>
    <span><strong>${bi('上传或拖入稿件', 'Upload or drop a file')}</strong><small>DOCX · PDF · TXT · MD</small></span>
  </button>
  <div class="or"><span>${bi('或直接填写', 'Or enter text')}</span></div>
  <div class="group"><label for="title">${bi('题名', 'Title')}</label><textarea id="title" rows="3" maxlength="1500" placeholder="${bi('中文或英文题名', 'Chinese or English title')}" spellcheck="false">${esc(draft.title)}</textarea></div>
  <div class="group"><div class="labelrow"><label for="abstract">${bi('摘要', 'Abstract')}</label><span id="wc">${lengthText(draft.abstract)}</span></div><textarea id="abstract" maxlength="14000" rows="7" placeholder="${bi('可粘贴中文、英文或双语摘要', 'Paste a Chinese, English or bilingual abstract')}" spellcheck="false">${esc(draft.abstract)}</textarea></div>
  <div class="group"><div class="labelrow"><label for="keywords">${bi('关键词', 'Keywords')}</label><span>${bi('可选', 'Optional')}</span></div>
    <div id="tagbox" class="tagbox"><div id="kwlist">${kwHtml()}</div><input id="newkw" type="text" placeholder="${draft.keywords ? bi('+ 添加', 'Add') : bi('输入后按回车', 'Enter keywords')}" aria-label="${bi('添加关键词', 'Add keywords')}"></div>
    <input type="hidden" id="keywords" value="${esc(draft.keywords)}">
  </div>
  <div class="group inline"><label for="kind">${bi('文章类型', 'Type')}</label>${select('kind', kinds, draft.kind)}</div>
  <button class="refOpen" data-act="refs">${icon('book-open', 16)}<span>${bi('导入参考文献', 'Add references')}</span>${Object.keys(draft.references || {}).length ? `<b>${Object.keys(draft.references).length}</b>` : '<small>RIS · BibTeX</small>'}${icon('chevron-right', 14)}</button>
  <div class="actions">${btn('match', dirty ? bi('开始匹配', 'Find journals') : bi('重新匹配', 'Match again'), 'sparkles', 'btn primary large', 'id="matchBtn"')}${ico('save', 'save', bi('保存稿件到本机', 'Save locally'), '', 'btn save')}</div>
  <div class="footnote">${icon('shield-check', 15)}${bi('稿件留在本机，默认不保存', 'Local only. Save manually.')}</div>
  </aside>`
}
function changeKw(i) {
  const txt = $('#newkw').value.trim()
  if (txt && isExample) detachExample('newkw')
  getInput()
  let arr = draft.keywords
    .split(/[;,，；、\n]/)
    .map((t) => t.trim())
    .filter(Boolean)
  if (typeof i === 'number') arr.splice(i, 1)
  else if (txt)
    arr.push(
      ...txt
        .split(/[;,，；、\n]/)
        .map((t) => t.trim())
        .filter(Boolean)
    )
  else return
  draft.keywords = [...new Set(arr)].join('; ').slice(0, 1600)
  $('#keywords').value = draft.keywords
  $('#newkw').value = ''
  $('#newkw').placeholder = draft.keywords ? bi('+ 添加', 'Add') : bi('输入后按回车', 'Enter keywords')
  $('#kwlist').innerHTML = kwHtml()
  markChanged()
}
function renderView() {
  setNav()
  if (view === 'match') {
    main.innerHTML = `<div class="workspace">${form()}<section id="right"><div id="change" class="notice" ${dirty ? '' : 'hidden'}>${icon('info', 16)}${bi('稿件尚未匹配，下方保留的是上次结果。', 'Showing previous results.')}${btn('match', bi('立即匹配', 'Match'), '', 'textbtn blue')}</div><div id="results"></div></section></div>`
    if (match) {
      result = match
      renderResults()
    } else
      $('#results').innerHTML =
        `<div class="card empty">${icon('file-search', 40)}<h3>${bi('填写稿件开始匹配', 'Start a match')}</h3><p>${bi('支持题名、摘要或关键词。也可以先载入示例。', 'Enter a title, abstract or keywords, or load an example.')}</p>${btn('examples', bi('载入示例', 'Try a sample'), 'files')}</div>`
  } else if (view === 'atlas') renderAtlas()
  else if (view === 'history') renderHistory()
  else {
    let stars = view === 'stars'
    main.innerHTML = `<div class="pagebar"><div><h1>${stars ? bi('收藏对比', 'Saved journals') : bi('期刊库', 'Journals')}</h1><p>${stars ? bi('收藏保存在本机，可选择 2–4 本期刊横向比较。', 'Compare 2–4 locally saved journals.') : `${fmt(meta.total)} ${bi('本期刊', 'journals')}　·　${fmt(meta.zhNames)} ${bi('个中文刊名或别名', 'Chinese titles or aliases')}　·　${fmt(meta.scie)} SCIE`}</p></div>
      ${stars ? btn('compare', `${bi('对比', 'Compare')} <span id="pickN">${picked.length}/4</span>`, 'columns-3', 'btn primary') : btn('data', bi('管理和更新数据', 'Manage data'), 'database')}</div>
      <div class="searchline">${icon('search', 18)}<input type="search" id="search" placeholder="${bi('搜索期刊、ISSN、学科或出版社', 'Journal, ISSN, subject or publisher')}" value="${esc(filter().search || '')}"></div><div id="results"></div>`
  }
}
async function load(opts = {}) {
  if (view === 'atlas' || view === 'history' || (view === 'match' && !sent && !opts.doc)) return
  const no = ++reqNo
  const d = opts.doc || sent
  const r = await api('list', { doc: d, mode: view, filters: filter() })
  if (no !== reqNo) return false
  if (opts.doc) {
    sent = opts.doc
    dirty = false
    lastExample = isExample
    if ($('#change')) $('#change').hidden = true
    if ($('#matchBtn')) $('#matchBtn').innerHTML = icon('sparkles') + bi('重新匹配', 'Match again')
  }
  result = r
  if (view === 'match') match = r
  renderResults()
  return true
}
async function run() {
  changeKw()
  getInput()
  const d = docCopy(draft)
  if (dirty) quickCompare.clear()
  if (!Object.keys(d.references || {}).length && filters.sort === 'cited') filters.sort = 'fit'
  const b = $('#matchBtn')
  if (!d.title && !d.abstract && !d.keywords)
    return notify(bi('请上传稿件或填写内容', 'Add text or upload a file.'))
  filters.page = 0
  filters.tier = ''
  b.disabled = true
  try {
    const applied = await load({ doc: d })
    if (applied && innerWidth < 900) $('#right').scrollIntoView({ behavior: 'smooth', block: 'start' })
    return applied
  } finally {
    b.disabled = false
  }
}
function overview(r) {
  const s = r.summary
  const zone = [
    s.cas ? `${bi('中科院', 'CAS')} <b>${s.cas}</b>${locale === 'en' ? '' : '区'}` : '',
    s.q ? `JCR <b>Q${s.q}</b>` : '',
  ].filter(Boolean)
  const tid = r.info.topics[0]?.[0]
  const subject = subj(tid) || casName(s.major)
  const heading = r.info.weak
    ? bi('初筛', 'Preview')
    : s.target
      ? bi('主投建议', 'Target')
      : bi('候选', 'Shortlist')
  return `<section class="hero">
 <div class="kicker">${icon('sparkles', 17)}${bi('匹配概览', 'Overview')} ${lastExample ? lightTag(bi('示例', 'Demo'), 'demo') : ''}</div>
 <div class="headline">${s.total && zone.length ? `<span>${heading}</span> ${zone.join('<i></i>')}` : s.total ? bi('相关期刊', 'Related journals') : bi('暂无匹配', 'No matches')}</div>
 <div class="herosub">${subject ? `<button class="subjectLink" data-act="openSubject" data-id="${tid || ''}">${esc(subject)}</button><em></em>` : ''}${btn('assessment', bi('评估依据', 'Why these results') + icon('arrow-right', 14), '', 'textbtn blue')}</div></section>`
}
function cover(r, big = false) {
  const title = r.name
    .replace(/[^a-zA-Z0-9 -]/g, ' ')
    .split(/[\s-]+/)
    .filter((s) => s && !/^(of|the|for|and|on|in|at|to|a)$/i.test(s))
  const initials = (title.length > 1 ? title.map((s) => s[0]).join('') : r.name.slice(0, 3))
    .slice(0, 4)
    .toUpperCase()
  let h = 0
  for (const ch of r.name) h = (h * 31 + ch.charCodeAt(0)) % 99817
  const idx = h % 9
  const art = [
    '<path d="M-4 53 44 21M-3 58 42 27M0 61 47 33M5 63 44 41"/><circle cx="20" cy="36" r="9" fill="white" fill-opacity=".26"/>',
    Array.from(
      { length: 10 },
      (_, i) =>
        `<ellipse cx="20" cy="45" rx="${6 + i * 1.8}" ry="${18 - i * 0.7}" transform="rotate(${i * 9} 20 45)"/>`
    ).join(''),
    Array.from(
      { length: 11 },
      (_, i) => `<path d="M-2 ${29 + i * 2.4}Q14 ${22 + i * 3} 20 ${32 + i * 1.6}T44 ${30 + i * 2}"/>`
    ).join(''),
    '<path d="M1 41 13 24 29 49 41 30 30 61 15 38 9 52Z" fill="white" fill-opacity=".16"/><path d="M0 30 29 47 41 22M4 50 41 36M16 25 27 55"/>',
  ]
  return `<span class="cover c${idx} ${big ? 'big' : ''}" aria-hidden="true"><svg viewBox="0 0 40 54" fill="none"><text x="5" y="14" fill="white" font-size="${initials.length > 3 ? 8 : 10}" font-weight="700" font-family="Georgia">${esc(initials)}</text><path d="M5 18h28M5 20h19" stroke="white" stroke-width=".55" opacity=".6"/><g stroke="white" opacity=".62" stroke-width=".55">${art[(h >> 3) % 4]}</g></svg></span>`
}
function star(r, full = false) {
  const has = state.stars.includes(r.id)
  return btn(
    'star',
    full ? (has ? bi('已收藏', 'Saved') : bi('收藏', 'Save')) : '',
    'bookmark',
    `${full ? 'btn' : 'iconbtn'} star ${has ? 'saved' : ''}`,
    `title="${has ? bi('取消收藏', 'Unsave') : bi('收藏期刊', 'Save journal')}" aria-label="${has ? bi('取消收藏', 'Unsave') : bi('收藏期刊', 'Save journal')}" data-id="${r.id}"`
  )
}
function zone(r) {
  return r.cas ? (locale === 'en' ? `Tier ${r.cas}` : `${r.cas} 区`) : '—'
}
function quart(r) {
  return r.q ? `Q${r.q}` : '—'
}
function rating(r) {
  const adjustment = (r.boost || 0) + (r.citationBoost || 0)
  return r.fit
    ? `<div class="rating" title="${bi('匹配分满分 100，不能预测录用率。', 'Fit out of 100. Acceptance is unknown.')}${adjustment ? bi('排序调整合计 ', 'Total ranking adjustment ') + adjustment + bi(' 分', ' pts') : ''}"><b>${r.fit}</b>${adjustment ? `<small>${adjustment > 0 ? '+' : ''}${adjustment}</small>` : ''}<div><i style="width:${r.fit}%"></i></div></div>`
    : '—'
}
function row(r, rank) {
  const mode = view === 'match',
    checked = picked.includes(r.id)
  let info = mode
    ? [
        r.scie ? 'SCIE' : r.wos?.split(',')[0] || '',
        casName(r.major) || subj(subkey(r.subject)) || r.pub || r.id,
        r.review ? bi('综述刊', 'Review') : '',
        r.oa ? 'OA' : '',
      ]
    : [
        r.id,
        r.wos || bi('收录待核实', 'Index unverified'),
        casName(r.major),
        r.oa ? 'OA' : '',
        r.review ? bi('综述刊', 'Review') : '',
      ]
  const lang = recordLanguage(r)
  if (lang) info.splice(1, 0, lang)
  if (r.added && !r.volume && !(r.langs || []).some((n) => n >= 3))
    info.unshift(bi('近期待核实', 'Check activity'))
  if (r.decision?.rate != null) info.push(bi('全刊录用率 ', 'Acceptance ') + r.decision.rate + '%')
  return `<tr data-journal="${r.id}">
    <td class="journal"><div class="publine">
    ${view === 'stars' ? `<input type="checkbox" data-pick="${r.id}" aria-label="${bi('选择', 'Select')} ${esc(r.name)}" ${checked ? 'checked' : ''}>` : `<span class="rank">${rank}</span>`}
    ${mode ? `<input data-quick="${esc(r.id)}" type="checkbox" title="${bi('加入对比', 'Compare')}" aria-label="${bi('对比', 'Compare')} ${esc(r.name)}" ${quickCompare.has(r.id) ? 'checked' : ''}>` : ''}
    ${cover(r)}<div class="jm"><button data-act="detail" data-id="${r.id}" title="${esc(r.name)}">${displayName(r)}</button><div class="muted" title="${esc(info.filter(Boolean).join(' · '))}">${info.filter(Boolean).map(esc).join('<em></em>')}${r.userYear ? bi(' · 本地修订', ' Edited') : ''}</div>${mode ? evidenceButton(r) : ''}</div>
    </div></td>
    <td>${rating(r)}</td><td class="metric" title="${r.casYear || ''} ${esc(r.major)}">${zone(r)}</td>
    <td class="metric" title="${esc(categoryLabel(r.category))} ${esc(r.rank)}">${quart(r)}${r.qs.length > 1 ? '<sup>⁺</sup>' : ''}</td>
    <td class="metric">${esc(r.jif || '—')}</td>
    <td>${tagTier(r.tier)}</td><td>${star(r)}</td></tr>`
}
function filterCount() {
  return (
    ['subject', 'language', 'cas', 'q', 'oa', 'minif', 'top', 'rateOnly', 'budget', 'major', 'domain'].filter(
      (k) => filter()[k]
    ).length + Number(!!filter().index)
  )
}
function emptyResults() {
  return `<div class="empty">${icon('book-search', 36)}<h3>${view === 'stars' && !state.stars.length ? bi('还没有收藏的期刊', 'No saved journals') : bi('没有符合条件的结果', 'No results')}</h3><p>${view === 'stars' && !state.stars.length ? bi('点击期刊右边的书签，即可在这里进行横向对比。', 'Bookmark journals to compare them here.') : bi('可以放宽筛选条件，或补充更具体的关键词。', 'Relax filters or add specific keywords.')}</p>${view === 'stars' && !state.stars.length ? btn('home', bi('去选刊', 'Match'), 'compass') : btn('resetFilters', bi('重置筛选', 'Reset'), 'rotate-ccw')}</div>`
}
function renderResults() {
  const r = result,
    f = filter(),
    isM = view === 'match'
  const label = isM
    ? bi('推荐期刊', 'Matches')
    : view === 'stars'
      ? bi('我的收藏', 'Saved')
      : bi('期刊目录', 'Directory')
  const sorts = {
    fit: bi('匹配优先', 'Best fit'),
    ...(isM ? { evidence: bi('相近论文优先', 'Similar titles first') } : {}),
    ...(isM && Object.keys(sent?.references || {}).length
      ? { cited: bi('引用优先', 'Most cited here') }
      : {}),
    target: bi('主投优先', 'Targets first'),
    jif: bi('影响因子从高到低', 'JIF ↓'),
    cas: bi('中科院分区', 'CAS tier'),
    cost: bi('APC 从低到高', 'APC ↑'),
    name: bi('期刊名 A–Z', 'Journal A–Z'),
  }
  const fc = filterCount()
  const count = isM ? r.summary.total : r.total
  const n = Math.ceil(r.total / 12)
  $('#results').innerHTML = `${isM ? overview(r) : ''}
  ${!meta.years.jcrYear ? `<div class="notice">${bi('未安装完整分区数据，仅有主题匹配。', 'No local ranking files. Topic matching is available.')}${btn('data', bi('更新分区', 'Get rankings'), 'database', 'textbtn blue')}</div>` : ''}
  <section class="card journalCard">${subjectChip(f)}
   <div class="cardtop"><h2>${label}<span>${fmt(count)}</span></h2><div class="buttons">
   ${btn('filters', fc ? bi('筛选 · ', 'Filters ') + fc : bi('筛选', 'Filters'), 'sliders-horizontal', fc ? 'btn tinted' : 'btn')}
   ${btn('export', bi('导出', 'Export'), 'download', 'btn', count ? '' : 'disabled')}</div></div>
   ${isM ? `<div id="selectionTools">${selectionTools()}</div>` : ''}
   <div class="tabsbar">${
     isM
       ? `<div class="tabs">${Object.entries({
           '': '全部',
           target: bi('主投', 'Target'),
           reach: bi('冲刺', 'Reach'),
           backup: bi('备选', 'Backup'),
           check: bi('待核对', 'Check'),
           unknown: bi('信息不足', 'Unrated'),
         })
           .filter(([k]) => !k || r.counts[k] || k === f.tier)
           .map(
             ([k, v]) =>
               `<button class="${(f.tier || '') === k ? 'selected' : ''}" data-tier="${k}">${{ target: pair('主投', 'Target'), reach: pair('冲刺', 'Reach'), backup: pair('备选', 'Backup'), check: pair('核对', 'Check'), unknown: pair('待定', 'Unrated'), '': pair('全部', 'All') }[k]}${k ? `<span>${r.counts[k] || 0}</span>` : ''}</button>`
           )
           .join('')}</div>`
       : `<span class="muted">${esc(f.index || bi('所有收录类型', 'All indexes'))} · ${lastExample ? bi('示例稿件匹配分', 'Demo scores') : sent ? bi('当前稿件匹配分', 'Current scores') : bi('尚未载入稿件', 'No manuscript')}</span>`
   }
    <div class="sort">${icon('arrow-down-up', 15)}<span>${sorts[f.sort]}</span>${icon('chevron-down', 14)}<select id="sort" aria-label="${bi('期刊排序', 'Sort by')}">${Object.entries(
      sorts
    )
      .map(([k, v]) => option(k, v, f.sort))
      .join('')}</select></div></div>
    ${
      r.rows.length
        ? `<div class="tablebox"><table class="journals"><thead><tr><th>${bi('期刊名称', 'Journal')}</th><th>${pair('匹配分', 'Fit')} <button title="${bi('分数说明', 'Scoring')}" data-act="help">${icon('circle-help', 13)}</button></th><th>${pair('中科院', 'CAS')}</th><th>JCR</th><th>${pair('影响因子', 'JIF')}</th><th>${pair('建议', 'Strategy')}</th><th></th></tr></thead>
    <tbody>${r.rows.map((v, i) => row(v, i + 1 + f.page * 12)).join('')}</tbody></table></div>
    <div class="pageline"><small>${isM ? (f.index || bi('全部收录', 'All indexes')) + bi(' · 最多展示 100 本候选', ' Up to 100 matches') : bi('共 ', 'Total ') + fmt(count) + bi(' 本', ' journals')}</small>
    <div>${ico('prev', 'chevron-left', bi('上一页', 'Previous'), f.page ? '' : 'disabled')} ${f.page + 1} / ${n} ${ico('next', 'chevron-right', bi('下一页', 'Next'), f.page < n - 1 ? '' : 'disabled')}</div></div>`
        : emptyResults()
    }
  </section>
  <p class="fine">${bi('匹配分反映主题相似度，⁺ 表示跨学科分区不同。', 'Fit measures topic similarity. ⁺ indicates different quartiles.')}<br>${esc(source)} · CAS ${meta.years.casYear || '—'} / JIF ${meta.years.jcrYear || '—'} · ${bi('年份详见期刊详情', 'See profile for years')}</p>`
}
function showFilters() {
  const f = filter()
  modal(
    bi('筛选期刊', 'Journal filters'),
    `<form id="filters"><div class="fields">
    ${field(bi('发文记录', 'Published in'), select('language', { '': bi('不限', 'Any'), zh: bi('中文', 'Chinese'), en: bi('英文', 'English'), both: bi('中英均有', 'Both') }, f.language))}
    ${field(
      bi('学科', 'Subject'),
      select(
        'subject',
        Object.fromEntries([
          ['', bi('不限', 'Any')],
          ...Object.keys(tree)
            .filter((k) => k[0] === 'F' || k === f.subject)
            .map((k) => [k, subj(k)]),
        ]),
        f.subject
      )
    )}
    ${field(bi('收录类型', 'Index'), select('index', { '': bi('不限', 'Any'), SCIE: 'SCIE', SSCI: 'SSCI', ESCI: 'ESCI', AHCI: 'AHCI' }, f.index))}
    ${field(bi('开放获取', 'Access'), select('oa', { '': bi('不限', 'Any'), yes: bi('全开放获取（OA）', 'Open access'), no: bi('非全开放获取', 'Not fully OA') }, f.oa))}
    ${field(bi('中科院大类分区', 'CAS tier'), select('cas', { '': bi('不限', 'Any'), 1: bi('1 区', 'Tier 1'), 2: bi('2 区', 'Tier 2'), 3: bi('3 区', 'Tier 3'), 4: bi('4 区', 'Tier 4') }, f.cas))}
    ${field(bi('JCR 分区', 'JCR quartile'), select('q', { '': bi('不限', 'Any'), 1: 'Q1', 2: 'Q2', 3: 'Q3', 4: 'Q4' }, f.q))}
    ${field(bi('最低影响因子', 'Min. JIF'), textInput('minif', f.minif, bi('不限', 'Any'), 'number'))}
    ${field(bi('费用上限', 'Max. APC (USD)'), textInput('budget', f.budget, bi('不限', 'Any'), 'number'))}
    </div>
    ${field(bi('中科院大类', 'CAS field'), select('major', Object.fromEntries([['', bi('不限', 'Any')], ...meta.majors.map((z) => [z, casName(z)])]), f.major))}
    ${field(bi('指定 JCR 学科', 'JCR category'), select('domain', Object.fromEntries([['', bi('根据主题自动选择', 'Auto by topic')], ...meta.cats.map((k) => [k, categoryLabel(k)])]), f.domain))}
    <label class="check"><input type="checkbox" name="top" ${f.top ? 'checked' : ''}>${bi('仅查看中科院 Top 期刊', 'CAS Top only')}</label>
    <label class="check"><input type="checkbox" name="rateOnly" ${f.rateOnly ? 'checked' : ''}>${bi('有期刊录用率记录', 'Published rate available')} (${meta.decisions})</label>
    <p class="note">${bi('发文筛选要求该语言至少有 3 条记录，不保证当前接受该语言。学科地图可细选研究主题。费用上限排除未知标价。', 'Language filters require 3+ recorded works, regardless of current policy. Choose finer topics in Subjects. A budget excludes unknown prices.')}</p>
    </form>`,
    btn('resetFilters', bi('恢复默认', 'Reset'), 'rotate-ccw', 'textbtn') +
      btn('applyFilters', bi('应用筛选', 'Apply'), 'check', 'btn primary')
  )
}
async function modify(data) {
  state = await api('state', data)
  setNav()
}
function showAssessment() {
  const { info, summary } = match
  const signals = info.signals
    .map(
      (s, i) =>
        `<label class="signal"><input type="checkbox" value="${i}" ${s.active ? 'checked' : ''}><span>${label(s.label)}<small>${s.quote ? bi('文本命中 “', 'Found “') + esc(s.quote) + '”' : bi('未自动识别，可手动补充', 'Check manually if applicable')}</small></span></label>`
    )
    .join('')
  modal(
    bi('稿件评估依据', 'Match rationale'),
    `<div class="pale"><h3>${esc(kinds[info.kind])} · ${lengthText(sent.abstract)}</h3><p>${info.weak ? bi('提供的信息较少，目前仅适合初筛。', 'Limited input. Treat this as a preliminary list.') : bi('请核实程序从稿件识别的研究线索。', 'Review the signals extracted from the manuscript.')}</p></div>
  <h3>${bi('匹配主题 ', 'Topics ')}${lightTag(info.semantic ? bi('本机语义 + 关键词', 'Local model + keywords') : bi('关键词', 'Keywords'), 'demo')}</h3>${info.topics.map((t) => `<div class="line">${subjectPair(t[0])}<small>${subjectPair(subkey(t[0]))}</small></div>`).join('') || `<p>${bi('未找到稳定的主题分类，建议补全摘要。', 'Add an abstract for a clearer classification.')}</p>`}
  <h3>${bi('研究设计线索', 'Research signals')}</h3><div id="signals">${signals}</div>
  <p class="note">${bi('关键词命中无法核定研究质量或创新性。勾选项只影响冲刺、主投和备选的划分，不改变原始匹配分。', 'These signals adjust strategy only. They cannot establish quality or novelty and do not change topic fit.')}</p>
  <h3>${bi('分区依据', 'Tier summary')}</h3><p>${bi(`按推荐优先级取前 ${summary.n} 本主投或相关候选，分别取最常见的中科院大类和 JCR 学科分区。两项可以来自不同期刊，分区只描述期刊。`, `Most common CAS and JCR tiers among the first ${summary.n} target or related journals in recommendation order. The two tiers may come from different journals and do not grade the paper.`)}</p>
  ${meta.semantic ? `<label class="check"><input id="useSemantic" type="checkbox" ${sent.semantic !== false ? 'checked' : ''}>${bi('使用本地 MiniLM 语义模型', 'Use multilingual MiniLM offline')}</label>` : ''}
  <label class="check"><input id="personal"  type="checkbox" ${sent.learn !== false ? 'checked' : ''}>${bi('使用本机反馈和投稿记录调整排序', 'Personalize with feedback and submission history')}</label>`,
    btn('resetSignals', bi('自动识别', 'Auto'), 'rotate-ccw', 'textbtn') +
      btn('applySignals', bi('更新投稿建议', 'Apply'), 'check', 'btn primary')
  )
}
const money = (v) =>
  v == null ? bi('待核实', 'Verify') : v === 0 ? bi('$0（须核实）', '$0 (verify)') : '$' + fmt(v)
const oaLabel = (r) =>
  r.oa
    ? bi('全开放获取', 'Full OA')
    : r.oa === false
      ? bi('非全开放获取', 'Not fully OA')
      : bi('模式待核实', 'Check access')
function partition(title, list, isCAS = false, chosen = '') {
  return `<h3>${title}</h3>${list.map(([n, z, p]) => `<div class="line"><div>${esc(categoryLabel(n))} ${chosen === n ? lightTag(bi('当前', 'Selected'), 'demo') : ''}</div><small>${esc(p || '')}</small><strong>${z ? (isCAS ? bi(z + ' 区', 'Tier ' + z) : 'Q' + z) : '—'}</strong></div>`).join('') || `<p>${bi('本地暂无此项数据。', 'Data unavailable.')}</p>`}`
}
function explanation(r) {
  if (!r.fit)
    return bi(
      '此刊未进入本次匹配范围。请结合期刊征稿范围和文章类型评估。',
      'Outside the current match. Check scope and article type.'
    )
  const pos = r.rank?.match(/^(\d+)\/(\d+)$/)
  const rank = pos ? `${bi('学科前', 'Top')} ${((100 * pos[1]) / pos[2]).toFixed(1)}% · ` : ''
  const spec = {
    reach: bi(
      '当前分区或学科位次较高，建议先核对核心创新和外推范围能否达到该刊近年论文的水平。',
      'A high-ranked journal. Compare your contribution and scope with its recent work.'
    ),
    target: bi(
      '主题较接近，分区与当前研究设计线索相符，建议优先核对近年文章、目标读者和投稿指南。',
      'A possible primary target by topic and ranking. Check recent papers, readership and guidelines.'
    ),
    backup: bi(
      '主题相关，分区或学科位次相对靠后，可作为后续投稿选择。仍需满足期刊的选题和方法要求。',
      'A potential fallback by topic and ranking. Check scope and method requirements.'
    ),
    check: bi(
      '主题证据偏弱，请先阅读该刊最近发表的同类论文，再决定是否纳入候选。',
      'Limited evidence of fit. Read recent related papers first.'
    ),
    unknown: bi(
      '缺少可用的分区信息，目前只能参考研究方向。',
      'No verified tier. Use the subject match only.'
    ),
  }
  return rank + (spec[r.tier] || '')
}
function published(r) {
  const d = r.decision
  if (!d)
    return `<p class="note">${bi('暂缺可核实的全刊录用率。可在数据管理中导入期刊公布的数据。', 'No journal-wide acceptance rate on file. Import published figures in Data.')}</p>`
  return `<div class="pale decisions"><h3>${bi('期刊整体统计', 'Journal statistics')}</h3>
    ${d.rate != null ? `<div class="line">${bi('全刊录用率', 'Acceptance')}<strong>${esc(d.rate)}%</strong></div>` : ''}
    ${d.days != null ? `<div class="line">${bi('投稿至首次决定中位数', 'Median first decision')}<strong>${esc(d.days)} ${bi('天', 'days')}</strong></div>` : ''}
    <p>${d.custom ? bi('导入年份', 'Year imported') : bi('查询日期', 'Checked')} ${esc(d.seen)} · ${external(d.url, d.custom ? bi('本地来源', 'Local source') : bi('Wiley 期刊主页', 'Wiley journal page')) || esc(d.url)}</p>
    <p>${bi('该统计涵盖不同稿件，不能直接当作本稿的录用概率。首次决定也可能是编辑拒稿。', 'Journal rates span different papers. First decisions include desk rejections.')}</p></div>`
}
function chance(r) {
  const p = r.personal
  return p.n >= 10
    ? `<div class="rate"><b>${p.rate}%</b> ${bi('历史录用比例', 'Past acceptance')} · ${p.wins}/${p.n}</div><p>95% Wilson · ${p.low}%–${p.high}% · ${bi('仅限个人已决记录', 'Personal decisions only')}</p>`
    : `<p class="note">${bi(`已有 ${p.n} 条个人已决记录，满 10 条显示历史比例。无法据此预测本稿录用率。`, `${p.n} personal decisions. History appears after 10 decisions and cannot predict acceptance.`)}</p>`
}
async function detail(id, callback = null) {
  const [r] = await api('details', { ids: [id], doc: sent, domain: filter().domain })
  if (!r) throw Error(bi('本地已无此刊数据', 'Journal unavailable'))
  detailId = id
  const topic = match?.info?.topics?.[0]?.[0] || 'other'
  const vote = state.votes[topic + '|' + id]
  const links = [
    external(r.url, bi('期刊主页', 'Website')),
    r.oid ? external('https://openalex.org/' + r.oid, 'OpenAlex') : '',
    external('https://mjl.clarivate.com/', bi('核查收录', 'Verify index')),
    external('https://www.fenqubiao.com/', bi('分区表', 'CAS')),
  ].join('')
  const idAttr = `data-id="${r.id}"`
  const mention = r.terms?.length
    ? `<div class="terms">${r.terms.map((t) => lightTag(t, 'demo')).join('')}</div>`
    : ''
  const metrics = [
    [bi('匹配分', 'Fit'), r.fit || '—'],
    [bi('中科院', 'CAS'), zone(r)],
    ['JCR', quart(r)],
    ['JIF ' + (r.jifYear || ''), r.jif || '—'],
  ]
  modal(
    bi('期刊详情', 'Journal profile'),
    `<div class="profileHead">${cover(r, true)}<div><h2>${displayName(r)}</h2><p>${esc(r.pub || bi('出版机构待核实', 'Publisher unverified'))} · ${esc(r.wos || bi('收录待核实', 'Index unverified'))}</p><small>ISSN · ${esc(r.ids.join(' / '))}</small></div></div>
   <div class="extlinks">${links}</div>
   ${r.aliases?.length ? `<p class="note">${bi('别名', 'Aliases')} · ${r.aliases.map(esc).join(' · ')}</p>` : ''}
   ${r.oid ? `<div class="langStats"><b>${bi('发文语言记录', 'Publication languages')} · 2021–2026</b><p>${bi('中文', 'Chinese')} ${fmt(r.langs[1])}　 ·　 ${bi('英文', 'English')} ${fmt(r.langs[0])}</p><small>${bi('OpenAlex 自动识别的论文与综述计数，可能漏收或误判。请在官网核实投稿语言。', 'OpenAlex language detection can be incomplete or inaccurate. Check submission languages with the publisher.')}</small></div>` : ''}
   ${r.watch ? `<div class="notice">${esc(r.watch)} · ${bi('投稿前请核对收录', 'Check indexing before submission')} · Master Journal List</div>` : ''}
   ${r.userYear ? `<div class="notice">${r.userYear} · ${esc(r.source)} · ${bi('本地修订', 'Local edits')} ${esc(r.edited.map((k) => ({ name: bi('期刊名', 'A–Z Journal A–Z'), cas: bi('大类分区', 'CAS tier'), cr: bi('大类排名', 'Field rank'), major: bi('大类', 'Field'), wos: bi('收录', 'Index'), jcr: bi('JCR 分区', 'JCR quartile'), jif: 'JIF', oa: bi('开放模式', 'Access'), review: bi('综述刊', 'Review'), top: 'Top', apc: 'APC', keywords: bi('主题词', 'Keywords'), decision: bi('全刊统计', 'Rates') })[k] || k).join('、'))}</div>` : ''}
   <div class="metrics">${metrics.map(([k, v]) => `<div><small>${k}</small><b>${esc(v)}</b></div>`).join('')}</div>
   <h3>${bi('投稿机会 ', 'Strategy ')}${r.tier ? tagTier(r.tier) : ''} ${lastExample ? lightTag(bi('示例', 'Demo'), 'demo') : ''}</h3><p>${explanation(r)}</p>
   ${published(r)}${chance(r)}${r.review ? `<div class="notice">${bi('分区表标记为综述刊，请核对是否接受自由投稿。', 'Review journal. Check whether unsolicited submissions are accepted.')}</div>` : ''}
   ${r.boost ? `<p>${bi('个性化调整', 'Personal adjustment')} ${r.boost}</p>` : ''}
   ${mention}
   ${r.fit ? `<h3>${bi('相近论文题名', 'Similar paper titles')}</h3>${supportingPapers(r)}` : ''}
   <h3>${bi('这本刊常发什么', 'Top published topics')}</h3>
   ${
     r.profileTopics
       .slice(0, 5)
       .map(
         ([t, n, hit, tid, extra]) =>
           `<div class="line"><div>${subjectPair(tid)}${extra ? bi('（补充记录）', ' (supplement)') : ''}</div>${hit ? lightTag(bi('匹配', 'Match'), 'target') : ''}<small>${fmt(n)} ${bi('篇', 'works')}</small></div>`
       )
       .join('') || `<p>${bi('暂缺主题画像，仅有刊名或分类信息。', 'No topic profile on file.')}</p>`
   }
   <p class="note">${bi('OpenAlex 的累计主题计数可重复，不能相加作为总发文量。', 'OpenAlex topic counts overlap.')}</p>
   <h3>${bi('其他近期题名', 'Other local titles')}</h3>
   ${r.papers.map(([t, y, d]) => `<div class="paper"><small>${esc(y)}</small>${external(d, t)}</div>`).join('') || `<p>${bi('暂无其他题录。可按下方按钮联网补充。', 'No further titles. Refresh online to add recent examples.')}</p>`}
   ${r.sample ? `<p class="note">${bi('本地样本总数，按年份展示', 'Local sample size, newest first')} · ${r.sample}</p>` : ''}
   ${r.oid ? btn('refreshProfile', bi('联网更新本刊资料和题录', 'Refresh online'), 'refresh-cw', 'btn', idAttr) : ''}
   <p class="note">${bi('仅发送 OpenAlex 刊号，资料日期', 'Only the journal ID is sent to OpenAlex. Data as of')} ${r.refreshed || meta.stamp}。</p>
   ${partition(bi('中科院大类 · ', 'CAS field · ') + (r.casYear || '—'), r.major || r.cas ? [[casName(r.major) + (r.top ? ' · Top' : ''), r.cas, r.cr]] : [], true)}
   ${r.small.length ? partition(bi('中科院小类 · ', 'CAS subfield · ') + meta.years.casYear, r.small, true) : ''}
   ${partition(bi('JCR 学科 · ', 'JCR category · ') + (r.jcrYear || '—'), r.jcr, false, r.category)}
   <h3>${bi('出版与费用', 'Publishing & fees')}</h3>
   <div class="line">${bi('出版模式', 'Access')}<strong>${oaLabel(r)}</strong></div>
   <div class="line">${bi('OA 标价（美元）', 'Listed APC (USD)')}<strong>${money(r.apc)}</strong></div>
   <div class="line">${bi('2025 年作品量（OpenAlex）', '2025 works')}<strong>${r.volume == null ? '—' : fmt(r.volume)}</strong></div>
   <p class="note">${bi('标价与实际应付可能不同，非全 OA 也可能提供自选开放路线。费用及收录请在投稿前复核。', 'Verify fees, optional OA routes and indexing before submission.')}</p>
   ${sent ? `<div class="feedback"><b>${bi('与稿件相符吗？', 'Good fit?')}</b>${btn('vote', bi('符合', 'Yes'), 'thumbs-up', vote === 1 ? 'btn tinted' : 'btn', idAttr + ' data-v="1"')}${btn('vote', bi('不符', 'No'), 'thumbs-down', vote === -1 ? 'btn tinted' : 'btn', idAttr + ' data-v="-1"')}</div><p class="note">${bi('反馈仅用于本机的同主题排序。再次点击可取消。', 'Feedback only affects local ranking for this topic. Click again to undo.')}</p>` : ''}
   <p class="fine">${esc(source)}</p>`,
    star(r, true) + btn('record', bi('记录投稿', 'Log submission'), 'notebook-pen', 'btn primary', idAttr),
    'drawer',
    callback
  )
}
function renderHistory() {
  const records = state.history,
    done = records.filter((r) => ['desk', 'rejected', 'accepted'].includes(r.status))
  main.innerHTML = `<div class="pagebar"><div><h1>${bi('投稿记录', 'Submissions')}</h1><p>${bi('管理稿件与投稿进度。可用稿件代号代替真实题名。', 'Track progress using a manuscript code or title.')}</p></div>
    ${btn('newrecord', bi('添加投稿', 'Add'), 'plus', 'btn primary')}</div>
  <div class="historyLayout"><section class="card padded">
    <div class="cardtop"><h2>${bi('投稿进度 ', 'Progress ')}<span>${records.length}</span></h2>${records.length ? btn('exportHistory', bi('导出记录', 'Export'), 'download') : ''}</div>
    <div class="stats">${[
      [
        bi('跟进中', 'In progress'),
        records.filter((r) => ['sent', 'review', 'revision'].includes(r.status)).length,
      ],
      [bi('已录用', 'Accepted'), done.filter((r) => r.status === 'accepted').length],
      [bi('已拒稿', 'Rejected'), done.filter((r) => r.status !== 'accepted').length],
    ]
      .map(([k, v]) => `<div>${k}<b>${v}</b></div>`)
      .join('')}</div>
    ${
      records
        .map(
          (
            r
          ) => `<div class="record"><div><h3>${esc(r.label)}</h3><button class="textbtn blue" data-act="detail" data-id="${r.id}">${esc(r.name)}</button>
      <p>${esc(r.date)} · ${esc(r.notes || bi('暂无备注', 'No notes'))}</p></div>${lightTag(status[r.status], r.status === 'accepted' ? 'target' : 'demo')}
      ${ico('editRecord', 'pencil', bi('修改投稿', 'Edit'), `data-uid="${r.uid}"`)}${ico('delRecord', 'trash-2', bi('删除记录', 'Delete'), `data-uid="${r.uid}"`)}</div>`
        )
        .join('') ||
      `<div class="empty">${icon('notebook-pen', 36)}<h3>${bi('暂无投稿记录', 'No submissions')}</h3><p>${bi('在期刊详情里点击“记录投稿”，即可跟进审稿状态。', 'Select Log submission in a journal profile.')}</p></div>`
    }
    <p class="note">${bi('同一轮投稿请更新原记录，避免重复计数。每刊累计至少 10 条录用或拒稿记录后，详情页会显示个人历史比例及区间。', 'Update the original record to avoid duplicates. Personal rates appear after 10 decisions for the journal.')}</p></section>
    <section class="card padded"><div class="cardtop"><h2>${bi('本机稿件 ', 'Local drafts ')}<span>${state.drafts.length}</span></h2></div>
    ${state.drafts.map((d) => `<div class="record"><div><button data-act="openDraft" data-uid="${d.uid}" class="draftLink">${esc(d.label)}</button><p>${d.date}</p></div>${ico('delDraft', 'trash-2', bi('删除稿件', 'Delete draft'), `data-uid="${d.uid}"`)}</div>`).join('') || `<p class="muted">${bi('在智能选刊页点击保存图标后，稿件会出现在这里。', 'Drafts saved from Match appear here.')}</p>`}</section></div>`
}
function editRecord(id, uid) {
  const r = state.history.find((x) => x.uid === uid)
  const day = new Date(),
    today = new Date(day.getTime() - day.getTimezoneOffset() * 60000).toISOString().slice(0, 10)
  modal(
    r ? bi('修改投稿记录', 'Edit submission') : bi('记录投稿', 'Log submission'),
    `<form id="recordForm">
    <input type="hidden" name="id" value="${esc(id)}"><input type="hidden" name="uid" value="${esc(uid)}">
    <input type="hidden" name="topic" value="${esc(r?.topic ?? (!lastExample ? match?.info?.topics?.[0]?.[0] || '' : ''))}">
    ${field(bi('期刊', 'Journal'), `<div class="plainName" id="recordName">${esc(r?.name || '')}</div>`)}
    ${field(bi('稿件代号或题名', 'Manuscript ID or title'), textInput('label', r?.label || '', bi('例如 MS-01', 'e.g. MS-01')))}
    <div class="fields">${field(bi('当前状态', 'Status'), select('status', status, r?.status))}${field(bi('投稿日期', 'Date'), textInput('date', r?.date || today, '', 'date'))}</div>
    ${field(bi('备注', 'Notes'), `<textarea name="notes" rows="4" maxlength="2000" placeholder="${bi('稿号、编辑意见或下次跟进日期', 'Manuscript ID, comments or next follow-up')}">${esc(r?.notes)}</textarea>`)}
    <p class="note">${bi('仅保存表内信息和关联的主题编号，不记录全文或附件。', 'Saves form entries and topic ID only.')}</p></form>`,
    btn('close', bi('取消', 'Cancel')) + btn('saveRecord', bi('保存记录', 'Save'), 'check', 'btn primary')
  )
  if (!r)
    api('details', { ids: [id] })
      .then(([j]) => {
        if ($('#recordName')) $('#recordName').textContent = j.name
      })
      .catch(warn)
}
async function compare() {
  const ids = view === 'match' ? Array.from(quickCompare.keys()) : picked
  if (ids.length < 2) return notify(bi('请先勾选 2–4 本期刊', 'Select 2–4 journals'))
  const data = await api('details', { ids, doc: sent, domain: filter().domain })
  const specs = [
    [
      bi('期刊', 'Journal'),
      (r) => `<button class="draftLink" data-act="compareDetail" data-id="${r.id}">${esc(r.name)}</button>`,
    ],
    [bi('匹配分', 'Fit'), (r) => r.fit || '—'],
    [bi('投稿建议', 'Strategy'), (r) => tagTier(r.tier)],
    [
      bi('相近论文', 'Similar paper'),
      (r) => (r.related?.length ? external(r.related[0].doi, r.related[0].title) : '—'),
    ],
    [bi('本稿引用', 'Times cited here'), (r) => r.cited || '—'],
    [bi('收录', 'Index'), (r) => esc(r.wos || '—')],
    [bi('中科院', 'CAS'), (r) => `${esc(casName(r.major))} ${zone(r)} ${r.top ? 'Top' : ''}`],
    [
      'JCR',
      (r) =>
        r.jcr.map((c) => esc(categoryLabel(c[0])) + ' · ' + (c[1] ? 'Q' + c[1] : '—')).join('<br>') || '—',
    ],
    ['JIF', (r) => esc(r.jif || '—') + ' ' + (r.jifYear ? '(' + r.jifYear + ')' : '')],
    [bi('开放模式', 'Access'), oaLabel],
    [bi('OA 标价', 'APC'), (r) => money(r.apc)],
    [
      bi('常见主题', 'Topics'),
      (r) =>
        r.profileTopics
          .slice(0, 3)
          .map((t) => subjectPair(t[3]))
          .join('<br>') || '—',
    ],
    [
      bi('全刊录用率', 'Acceptance'),
      (r) => (r.decision?.rate == null ? '—' : esc(r.decision.rate) + '% · ' + esc(r.decision.seen)),
    ],
    [
      bi('首次决定中位数', 'Median first decision'),
      (r) => (r.decision?.days == null ? '—' : esc(r.decision.days) + bi(' 天', ' days')),
    ],
    [
      bi('本人记录', 'My records'),
      (r) =>
        r.personal.n
          ? `${r.personal.wins} ${bi('录用', 'accepted')} / ${r.personal.n} ${bi('已决', 'decisions')}`
          : bi('暂无', 'No data'),
    ],
    [bi('链接', 'Links'), (r) => external(r.url, bi('期刊主页', 'Website')) || '—'],
  ]
  modal(
    bi('期刊对比', 'Compare') + (lastExample ? bi(' · 示例稿件', ' Demo') : ''),
    `<div class="tablebox"><table class="compare">${specs.map(([title, fn]) => `<tr><th>${title}</th>${data.map((j) => `<td>${fn(j)}</td>`).join('')}</tr>`).join('')}</table></div><p class="fine">${esc(source)}</p>`,
    '',
    'wide'
  )
}
function dataPanel() {
  const m = meta
  const row = (title, desc, end) =>
    `<div class="source"><div><b>${title}</b><p>${desc}</p></div><div>${end}</div></div>`
  const missing = bi('未安装', 'Not installed')
  modal(
    bi('数据管理', 'Data & updates'),
    `<div class="pale"><h3>${fmt(m.total)} ${bi('本期刊', 'journals')} · ${fmt(m.scie)} SCIE</h3><p>${bi('仅手动更新和打开外链时联网，稿件及个人记录留在本机。', 'Only manual updates and external links go online. Manuscripts and history stay on this device.')}</p></div>
 <h3>${bi('期刊分区', 'Rankings')}</h3>
 ${row(bi('中科院大类、小类及 Top', 'CAS tiers & Top'), 'CAS · ' + fmt(m.counts.cas), m.years.casYear || missing)}
 ${row(bi('JCR 分区及影响因子', 'JCR quartiles & JIF'), 'Journal Citation Reports © Clarivate · ' + fmt(m.counts.jcr), m.years.jcrYear || missing)}
 <p>${external('https://github.com/hitfyd/ShowJCR', 'ShowJCR')} · ${bi('第三方镜像，仅供个人参考。请到官方渠道核对。', 'Third-party mirror for personal reference. Confirm with official sources.')} ${external('https://mjl.clarivate.com/', 'Master Journal List')} / ${external('https://jcr.clarivate.com/', 'JCR')} / ${external('https://www.fenqubiao.com/', 'CAS')}</p>
 <div class="buttons">${btn('sync', bi('更新分区', 'Update rankings'), 'refresh-cw', 'btn primary')}${m.rollback ? btn('rollback', bi('切回上一版', 'Roll back'), 'rotate-ccw') : ''}</div>
 <p class="note">${bi('分区快照', 'Ranking snapshot')} ${m.years.date || missing} · ${esc(m.years.revision?.slice(0, 8))} · ${m.skipped} ${bi('条 ISSN 冲突已跳过', 'ISSN conflicts skipped')}</p>
 <h3>${bi('本地模型与开放数据', 'Offline model & open data')}</h3>
 ${row(bi('匹配引擎', 'Matching engine'), m.semantic ? 'paraphrase-multilingual-MiniLM-L12-v2 · ONNX' : bi('仅使用词项与主题', 'Keywords and topics only'), m.semantic ? bi('已启用', 'Ready') : bi('未载入', 'Missing'))}
 ${row('OpenAlex · ' + bi('学科地图', 'Subjects'), `${m.fieldCount} ${bi('学科', 'fields')} · ${m.subCount} ${bi('子学科', 'subfields')} · ${fmt(m.linked)} / ${fmt(m.topicCount)} ${bi('主题有关联期刊', 'topics with journal links')}`, m.stamp)}
 ${row(bi('发文语言', 'Published languages'), `${bi('中文', 'Chinese')} ${fmt(m.zhCount)} · ${bi('英文', 'English')} ${fmt(m.enCount)}`, '2021–26')}
 <p class="note">${bi('每种语言至少 3 条文章或综述记录。依据 OpenAlex 标记，数量可重叠，有漏收。以出版方征稿要求为准。', 'At least three articles or reviews per language according to OpenAlex. Coverage is incomplete and counts may overlap. Check current author guidelines.')}</p>
 ${row(bi('题名匹配库', 'Title matching'), fmt(m.titleRows) + ' / ' + fmt(m.titleSources) + ' ' + bi('本期刊', 'journals'), m.titleVectors ? bi('向量已载入', 'Vectors ready') : bi('关键词', 'Keywords'))}
 <p class="note">${bi('从公开题录抽样，以英文为主。语义模型支持中文跨语种匹配。未检出相近题名时，仍请核对期刊范围。', 'The sample is mostly English. Multilingual matching supports Chinese queries. Check scope even when no title is found.')}</p>
 ${row(bi('原始题录样本', 'Original title sample'), fmt(m.papers) + ' / ' + fmt(m.samples) + ' ' + bi('本期刊', 'journals'), m.updates + ' ' + bi('已更新', 'refreshed'))}
 ${row(bi('期刊整体录用率', 'Acceptance data'), bi('期刊主页与本地修订，详见各刊来源。', 'Publisher pages and local edits. See individual sources.'), m.decisions)}
 <h3>${bi('导入表格', 'Import data')} ${lightTag(m.custom, 'demo')}</h3>
 <p>${bi('支持 CSV 和 XLSX 首张表，中英文表头均可。按 ISSN 合并，同刊新行替换原修订。录用率填 0 到 100 并注明来源。', 'Use the template with Chinese or English headers in CSV or the first XLSX sheet. Each ISSN replaces its previous edit. Cite a source for rates from 0 to 100.')}</p>
 <div class="buttons">${btn('template', bi('下载模板', 'Template'), 'file-down')}${btn('import', bi('导入表格', 'Import'), 'file-up')}${m.custom ? btn('resetData', bi('移除修订', 'Reset edits'), 'rotate-ccw', 'textbtn') : ''}</div>
 <h3>${bi('个人数据', 'Personal data')}</h3><p class="note path">${esc(m.home)}</p>
 <div class="buttons">${btn('clearVotes', bi('重置偏好', 'Reset votes'), 'undo-2')}${btn('erase', bi('清除记录', 'Erase data'), 'trash-2', 'btn danger')}</div><p class="fine">JournalPilot v${m.version} · MIT · OpenAlex CC0 · MiniLM Apache 2.0 · Lucide ISC</p>`
  )
}
function showHelp() {
  const steps = [
    [
      '准备稿件',
      'Manuscript',
      '中文、英文和混合文本均可。粘贴题名、摘要和关键词，或导入 DOCX、文本 PDF、TXT、MD。扫描件需先识别。示例均为虚构。',
      'Paste Chinese, English or mixed text. Import DOCX, text PDFs, TXT or Markdown. Scans require OCR. Samples are fictional.',
    ],
    [
      '学科和发文语言',
      'Subjects & languages',
      '默认包含全部索引。可按学科地图、SCIE、SSCI、AHCI、ESCI 和发文语言筛选。中或 EN 表示有至少三条该语言记录，不能证明当前接受该语言。学科目录沿用 OpenAlex，中文主题为参考译名。',
      'All indexes are included by default. Use Subjects or filter by citation index and language. A 中 or EN badge indicates at least three recorded works, regardless of current policy. Chinese topic labels are assisted translations.',
    ],
    [
      '匹配分与分区',
      'Fit & tiers',
      '匹配分综合多语 MiniLM、关键词、刊名和主题集中度，仅适合单次检索内部比较。JCR 默认选与稿件词项更接近的学科，并列时按来源顺序。可手动指定学科。',
      'Fit combines multilingual MiniLM, term evidence, journal names and topic concentration. Compare within a search only. JCR categories use keyword overlap, then source order. You can select a category manually.',
    ],
    [
      '制定投稿顺序',
      'Submission strategy',
      '匹配分低于 48 建议核对。按 0 至 4 项线索分别以学科前 32%、24.5%、16%、9.5%、5.5% 作为冲刺参考线。缺分区时显示待定。经验规则无法预测录用率，也不能衡量创新性。',
      'Check scores below 48. With 0–4 signals the reach thresholds are the top 32%, 24.5%, 16%, 9.5% and 5.5% respectively. Missing ranks remain unrated. Heuristics cannot predict acceptance or measure novelty.',
    ],
    [
      '题名与参考文献',
      'Titles and references',
      '相近题名来自部分期刊的公开样本。可直接勾选 2–4 刊对比。参考文献逐条核对后，可让候选刊排序增加 3 至 5 分。更换稿件请先清空，避免沿用引用来源。',
      'Titles are sampled. Compare 2–4 journals directly. Confirmed references add 3–5 points to ranking only. Clear the form before switching manuscripts.',
    ],
    [
      '个人记录',
      'Local records',
      '同主题反馈和投稿记录最多调整排序 ±6 分。收藏不改排序。仅主动保存的草稿、记录和偏好以明文存于本机。',
      'Feedback and submission outcomes adjust ranking by at most ±6 points for similar topics. Bookmarks do not affect ranking. Saved drafts, records and preferences are stored locally in plain text.',
    ],
  ]
  modal(
    bi('使用说明', 'Guide'),
    steps.map(([z, e, zh, en], i) => `<h3>${i + 1}　${bi(z, e)}</h3><p>${bi(zh, en)}</p>`).join(''),
    btn('data', bi('数据来源', 'Sources'), 'database') + btn('close', bi('知道了', 'Done'), '', 'btn primary')
  )
}

function download(name, content, mime) {
  const handler = window.webkit?.messageHandlers?.saveFile
  if (handler) {
    handler.postMessage({ name, content })
    return
  }
  const u = URL.createObjectURL(new Blob([content], { type: mime }))
  const a = document.createElement('a')
  a.href = u
  a.download = name
  document.body.append(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(u), 5000)
}
function csv(name, rows) {
  const quote = (v) => {
    let s = String(v ?? '')
    if (/^[\s]*[=+\-@\t\r]/.test(s)) s = "'" + s
    return '"' + s.replaceAll('"', '""') + '"'
  }
  download(
    name + '.csv',
    '\ufeff' + rows.map((row) => row.map(quote).join(',')).join('\r\n'),
    'text/csv;charset=utf-8'
  )
}
function exportOptions() {
  modal(
    bi('导出选刊结果', 'Export'),
    `<p>${bi('按当前筛选及排序导出', 'Export current selection in ranked order')} · ${Math.min(100, result.total)} ${bi('本期刊', 'journals')}</p>
    <p class="note">${bi('导出包含期刊指标和判断依据，不包含稿件摘要。仅供个人选刊参考。', 'Includes journal metrics and evidence. Abstracts are excluded. For personal use.')}</p>`,
    btn('csv', bi('导出 CSV', 'CSV'), 'file-spreadsheet') +
      btn('report', bi('导出网页报告', 'HTML'), 'file-text', 'btn primary'),
    'compact'
  )
}
async function exportRows(html) {
  const { rows, info } = await api('list', {
    mode: view,
    filters: { ...filter(), page: 0, size: 100 },
    doc: sent,
  })
  const title = lastExample ? bi('示例稿件', 'Sample') : sent?.title || bi('当前筛选', 'Filtered journals')
  const cols = [
    bi('排序', 'Rank'),
    bi('期刊名称', 'Journal'),
    'ISSN',
    bi('匹配分', 'Fit'),
    bi('排序调整', 'Adjustment'),
    bi('投稿建议', 'Strategy'),
    bi('收录', 'Index'),
    bi('中科院大类', 'CAS field'),
    bi('中科院分区', 'CAS tier'),
    bi('分区年份', 'CAS year'),
    'Top',
    bi('JCR学科', 'JCR category'),
    bi('JCR分区', 'JCR quartile'),
    bi('JCR年份', 'JCR year'),
    bi('影响因子 (JIF)', 'JIF'),
    bi('JIF年份', 'JIF year'),
    bi('开放模式', 'Access'),
    bi('OA标价 USD', 'APC (USD)'),
    bi('命中词', 'Terms'),
    bi('全刊录用率%', 'Acceptance %'),
    bi('首决定中位天数', 'Median decision days'),
    bi('来源日期或导入年份', 'Source date or import year'),
    bi('全刊统计来源', 'Statistics source'),
    bi('来源', 'Source'),
    bi('研究主题', 'Topic'),
    bi('别名', 'Aliases'),
    '中文 Chinese 2021–26',
    '英文 English 2021–26',
    bi('相近论文题名', 'Similar titles'),
    bi('相近论文 DOI', 'Similar paper DOIs'),
    bi('本稿引用', 'Times cited here'),
    bi('引用调整', 'Citation adjustment'),
  ]
  const data = rows.map((r, i) => [
    i + 1,
    r.name,
    r.id,
    r.fit,
    (r.boost || 0) + (r.citationBoost || 0),
    tiers[r.tier],
    r.wos,
    casName(r.major),
    r.cas,
    r.casYear,
    r.top ? bi('是', 'Yes') : '',
    categoryLabel(r.category),
    quart(r),
    r.jcrYear,
    r.jif,
    r.jifYear,
    oaLabel(r),
    r.apc,
    r.terms?.join('; '),
    r.decision?.rate,
    r.decision?.days,
    r.decision?.seen,
    r.decision?.url,
    [r.source, source].filter(Boolean).join(' · '),
    subj(r.subject),
    r.aliases.join(' | '),
    ...r.langs,
    (r.related || []).map((t) => t.title).join(' | '),
    (r.related || []).map((t) => t.doi).join(' | '),
    r.cited,
    r.citationBoost,
  ])
  if (!html) csv('刊向-选刊清单', [cols, ...data])
  else {
    const selected = [0, 1, 3, 5, 7, 8, 11, 12, 14, 18, 30]
    const appendix = rows
      .filter((r) => r.related?.length)
      .map(
        (r) =>
          `<h3>${esc(r.name)}</h3><ol>${r.related
            .filter((p) => /^https:\/\/doi\.org\/10\./i.test(p.doi))
            .map(
              (p) =>
                `<li>${esc(p.year)} · ${esc(p.title)} · <a rel="noreferrer" href="${esc(p.doi)}">${esc(p.doi)}</a></li>`
            )
            .join('')}</ol>`
      )
      .join('')
    const table = [cols, ...data].map(
      (row) => '<tr>' + selected.map((i) => '<td>' + esc(row[i] ?? '—') + '</td>').join('') + '</tr>'
    )
    download(
      '刊向-选刊报告.html',
      `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>刊向 · 选刊报告</title>
    <style>body{margin:5%;color:#172a46;font:14px/1.65 system-ui,sans-serif}h1{font-size:26px}table{width:100%;border-collapse:collapse;border-block:2px solid #19304c;font-size:12px}td{padding:9px 6px;vertical-align:top}thead{border-bottom:1px solid #19304c;font-weight:700}tr{break-inside:avoid}h4{color:#245dda}footer{color:#546889;margin-top:25px}@page{size:landscape;margin:15mm}</style>
    <body><h4>刊向　JOURNALPILOT　/　${esc(new Date().toLocaleDateString())}</h4><h1>${esc(title)}</h1><p>${esc(info.topics?.map((t) => subj(t[0])).join(' · ') || bi('期刊筛选', 'Journal search'))}</p>
    <p>${bi('中科院大类', 'CAS')} ${meta.years.casYear || '—'} · JIF ${meta.years.jcrYear || '—'} · ${bi('匹配分仅供比较主题相关性，不能作为录用概率。', 'Fit measures topical relevance. Acceptance is unknown.')}</p>
    <table><thead>${table[0]}</thead><tbody>${table.slice(1).join('')}</tbody></table>${appendix ? `<h2>${bi('相近论文题录 · 抽样', 'Related titles · sample')}</h2>${appendix}` : ''}<footer>${esc(source)} ${bi('年份和来源详见 CSV。', 'See CSV for years and sources.')}</footer></body></html>`,
      'text/html'
    )
  }
  close()
}
async function update(action, body = {}, file = null) {
  if (busy) return
  busy = true
  modal(
    bi('正在更新本地索引', 'Updating index'),
    `<div class="loading"><span class="spinner"></span>${bi('验证数据并重建本机索引…', 'Validating and indexing…')}</div>`,
    '',
    'compact'
  )
  try {
    const data = await api(action, body, file)
    meta = data.meta
    tree = await api('subjects')
    filter().page = 0
    close()
    notify(label(data.notice))
    renderView()
    await load()
    if (action === 'refresh') await detail(body.id)
    else dataPanel()
  } catch (e) {
    dataPanel()
    throw e
  } finally {
    busy = false
  }
}
async function importSheet(f) {
  const p = await api('preview', {}, f)
  ask(
    bi('确认导入', 'Import'),
    `${bi('匹配已有期刊', 'Existing journals')} ${p.matched} · ${bi('新增', 'New')} ${p.count - p.matched} · ${p.examples.join(' / ')}. ${bi('同刊旧修订将被替换', 'Replaces edits for these journals')}`,
    () => update('import', {}, f),
    bi('确认导入', 'Import')
  )
}
async function parseFile(f) {
  if (!f) return
  if (view !== 'match') return
  notify(bi('正在本地提取文本…', 'Extracting text locally…'), 7000)
  const no = ++reqNo
  const d = await api('parse', {}, f)
  if (no !== reqNo || view !== 'match') return
  quickCompare.clear()
  draft = { ...blank(), title: d.title, abstract: d.abstract, keywords: d.keywords }
  isExample = false
  dirty = true
  renderView()
  if ((d.abstract.length > 80 || /[一-龥]{8}/.test(d.abstract)) && d.title && d.notice.startsWith('已提取')) {
    if (!(await run())) return
    notify(
      bi(
        '已在本机初步匹配，请核对题名、摘要和关键词',
        'Matched locally. Check title, abstract and keywords.'
      ),
      4800
    )
  } else notify(label(d.notice), 5000)
}
function examplesPanel() {
  modal(
    bi('选择示例', 'Sample manuscripts'),
    `<p>${bi('虚构示例，仅供演示。载入将替换当前稿件。', 'These fictional examples will replace the current draft.')}</p><div class="demoLang">${field(bi('示例语言', 'Sample language'), select('sampleLang', { dual: '中英对照 · Both', zh: '中文', en: 'English' }, locale))}</div>${examples.map((e, i) => `<button class="choose" data-act="example" data-i="${i}"><div>${subjectPair(e.field)}<small>${esc(bi(e.zh.title, e.en.title, ' · '))}</small></div>${icon('chevron-right')}</button>`).join('')}`
  )
}
async function go(v) {
  getInput()
  clearTimeout(textTimer)
  reqNo++
  view = v
  renderView()
  window.scrollTo(0, 0)
  if (view !== 'history' && (view !== 'match' || sent)) await load()
}
async function useDoc(d, example) {
  close()
  draft = { ...blank(), ...d }
  isExample = example
  dirty = true
  filters = initial()
  view = 'match'
  renderView()
  await run()
}
async function adjustSignals(reset) {
  const overrides = {}
  if (!reset) $$('#signals input').forEach((e) => (overrides[e.value] = e.checked))
  sent.override = overrides
  sent.semantic = $('#useSemantic')?.checked ?? true
  sent.learn = $('#personal').checked
  if (!dirty) {
    draft.override = overrides
    draft.learn = sent.learn
    draft.semantic = sent.semantic
  }
  close()
  filters.tier = ''
  filters.page = 0
  await load()
}
function resetFilters() {
  if (view === 'match') filters = initial()
  if (view === 'library') browse = library()
  if (view === 'stars') starFilters = { page: 0, sort: 'fit' }
  if ($('#search')) $('#search').value = ''
}
function currentTopic() {
  return match?.info?.topics?.[0]?.[0] || 'other'
}
async function action(b) {
  const { act, id, uid } = b.dataset
  switch (act) {
    case 'locale':
      getInput()
      await modify({ action: 'locale', value: b.dataset.value })
      setLocale(state.locale)
      localize()
      if (isExample && draft.sampleIndex != null && !dirty) {
        draft = { ...draft, ...demo(examples[draft.sampleIndex], draft.sampleLang || locale) }
        sent = docCopy(draft)
      }
      renderView()
      await load()
      return
    case 'openSubject':
      query = ''
      branch = id || ''
      mapLimit = 60
      return go('atlas')
    case 'branch':
    case 'allSubjects':
      branch = id || ''
      query = ''
      mapLimit = 60
      renderAtlas()
      window.scrollTo(0, 0)
      return
    case 'moreSubjects':
      mapLimit += 60
      return atlasResults()
    case 'study':
      browse = { ...library(), subject: branch }
      return go('library')
    case 'studyMatch':
      filters = { ...initial(), subject: branch }
      return go('match')
    case 'removeSubject':
      Object.assign(filter(), { page: 0, subject: '', tier: '' })
      return load()
    case 'close':
      return close()
    case 'back':
      return back?.()
    case 'home':
      return go('match')
    case 'help':
      return showHelp()
    case 'data':
      return dataPanel()
    case 'sync':
      return update('ranks')
    case 'rollback':
      return ask(
        bi('恢复历史快照', 'Restore previous rankings'),
        bi('恢复后仍可切换回当前快照。自有表格不受影响。', 'Reversible. Local edits are preserved.'),
        () => update('rollback')
      )
    case 'refreshProfile':
      return update('refresh', { id })
    case 'template':
      return csv('JournalPilot-Template', [
        [
          'ISSN',
          '年份 / Year',
          '期刊名 / Journal',
          '收录 / Index',
          '中科院大类 / CAS field',
          '中科院分区 / CAS tier',
          'Top',
          'JCR学科 / JCR category',
          'JCR分区 / JCR quartile',
          '影响因子 / JIF',
          'OA',
          'APC_USD',
          '综述刊 / Review',
          '主题词 / Keywords',
          '期刊录用率% / Acceptance %',
          '首决定中位天数 / Median decision days',
          '来源 / Source',
        ],
      ])
    case 'import':
      return $('#sheet').click()
    case 'resetData':
      return ask(
        bi('移除自有表格', 'Remove edits'),
        bi(
          '将移除所有本地修订，恢复内置数据和分区快照。',
          'Clears imported values and restores bundled data and rankings.'
        ),
        () => update('reset'),
        bi('移除', 'Remove')
      )
    case 'clearVotes':
    case 'erase':
      return ask(
        act === 'erase' ? bi('清除全部个人记录', 'Clear personal data') : bi('重置偏好', 'Reset feedback'),
        act === 'erase'
          ? bi(
              '清除已保存稿件、收藏、投稿记录和偏好。此操作无法撤回。',
              'Permanently delete drafts, saved journals, submission history and feedback.'
            )
          : bi('取消所有符合与不符标记，保留投稿历史。', 'Clears fit votes but retains submission history.'),
        async () => {
          await modify({ action: act })
          if (act === 'erase') {
            picked = []
            quickCompare.clear()
            result = null
            match = null
            sent = null
            draft = blank()
            isExample = lastExample = false
            dirty = false
            renderView()
          }
          await go(view)
        },
        bi('确认清除', 'Clear')
      )
    case 'examples':
      return examplesPanel()
    case 'example':
      return useDoc(
        {
          ...demo(examples[+b.dataset.i], $('#sampleLang').value),
          sampleIndex: +b.dataset.i,
          sampleLang: $('#sampleLang').value,
        },
        true
      )
    case 'clear': {
      const clear = () => {
        reqNo++
        result = null
        quickCompare.clear()
        draft = blank()
        match = null
        sent = null
        dirty = false
        isExample = lastExample = false
        filters = initial()
        renderView()
        $('#title').focus()
      }
      return isExample || (!draft.title && !draft.abstract && !draft.keywords)
        ? clear()
        : ask(
            bi('清空当前稿件', 'Clear manuscript'),
            bi(
              '未保存的更改会丢失，已保存稿件不受影响。',
              'Unsaved changes will be lost. Saved drafts will remain.'
            ),
            clear,
            bi('清空', 'Clear')
          )
    }
    case 'upload':
      return $('#file').click()
    case 'delKw':
      return changeKw(Number(b.dataset.k))
    case 'match':
      return run()
    case 'save':
      changeKw()
      getInput()
      await modify({ action: 'draft', doc: { ...draft, example: isExample } })
      return notify(bi('已保存到“投稿记录 → 本机稿件”', 'Saved under Submissions → Local drafts.'))
    case 'openDraft': {
      const d = await api('draft', { uid })
      return useDoc(d, !!d.example)
    }
    case 'assessment':
      return showAssessment()
    case 'applySignals':
      return adjustSignals(false)
    case 'resetSignals':
      return adjustSignals(true)
    case 'detail':
      return detail(id)
    case 'compareDetail':
      return detail(id, compare)
    case 'star': {
      const enable = !state.stars.includes(id)
      await modify({ action: 'star', id, value: enable })
      if (!enable) picked = picked.filter((j) => j !== id)
      if (view === 'stars' && !enable && result.rows.length === 1 && starFilters.page) starFilters.page--
      if (view === 'stars' && $('#pickN')) $('#pickN').textContent = picked.length + '/4'
      if (view !== 'history') await load()
      const st = box.querySelector('.star')
      if (st) st.outerHTML = star({ id }, true)
      return notify(enable ? bi('已加入收藏对比', 'Saved') : bi('已移除收藏', 'Removed'))
    }
    case 'vote': {
      const topic = currentTopic(),
        v = Number(b.dataset.v)
      const value = state.votes[topic + '|' + id] === v ? 0 : v
      await modify({ action: 'vote', topic, id, value })
      const pos = box.querySelector('.modalScroll').scrollTop
      if (view !== 'history') await load()
      await detail(id, back)
      box.querySelector('.modalScroll').scrollTop = pos
      return notify(value ? bi('已记录本机反馈', 'Feedback saved') : bi('已撤销反馈', 'Feedback removed'))
    }
    case 'refs':
      return referencesPanel()
    case 'previewRefs':
      return previewRefs()
    case 'applyRefs':
      return setReferences(
        Object.fromEntries($$('[data-reference]:checked').map((x) => [x.dataset.reference, Number(x.value)]))
      )
    case 'clearRefs':
      return setReferences({})
    case 'copyReason':
      return copyReason(id)
    case 'proof':
      return proof(id)
    case 'fullFromProof':
      return detail(id, () => proof(id))
    case 'quickRemove':
      quickCompare.delete(id)
      $$('[data-quick]').forEach((el) => {
        if (el.dataset.quick === id) el.checked = false
      })
      $('#selectionTools').innerHTML = selectionTools()
      return
    case 'relatedOnly':
      Object.assign(filters, { page: 0, tier: '', relatedOnly: !filters.relatedOnly })
      return load()
    case 'filters':
      return showFilters()
    case 'resetFilters':
      close()
      resetFilters()
      return load()
    case 'applyFilters': {
      const form = $('#filters')
      if (!form.reportValidity()) return
      Object.assign(filter(), Object.fromEntries(new FormData(form)), {
        page: 0,
        top: form.elements.top.checked,
        rateOnly: form.elements.rateOnly.checked,
        tier: '',
      })
      close()
      return load()
    }
    case 'prev':
    case 'next':
      filter().page += act === 'next' ? 1 : -1
      await load()
      return $('.journalCard').scrollIntoView({ block: 'start' })
    case 'compare':
      return compare()
    case 'record':
      return editRecord(id)
    case 'newrecord':
      await go('library')
      $('#search').focus()
      return notify(
        bi('查找目标期刊，打开详情并点击“记录投稿”', 'Open the target journal and select Log submission.'),
        4000
      )
    case 'editRecord':
      return editRecord(state.history.find((r) => r.uid === uid).id, uid)
    case 'saveRecord': {
      const data = Object.fromEntries(new FormData($('#recordForm')))
      if (!data.label.trim() || !data.date)
        return notify(bi('请填写代号和投稿日期', 'Enter a manuscript code and submission date.'))
      await modify({ ...data, action: 'record' })
      close()
      notify(bi('已保存投稿记录', 'Submission saved'))
      if (view === 'history') renderHistory()
      else await load()
      return
    }
    case 'delDraft':
    case 'delRecord':
      return ask(
        bi('删除记录', 'Delete'),
        bi('此操作无法撤回。', 'This cannot be undone.'),
        async () => {
          await modify({ action: act === 'delDraft' ? 'del_drafts' : 'del_history', uid })
          renderHistory()
        },
        bi('删除', 'Delete')
      )
    case 'export':
      return exportOptions()
    case 'report':
      return exportRows(true)
    case 'csv':
      return exportRows(false)
    case 'exportHistory':
      return csv('刊向-投稿记录', [
        [
          bi('稿件', 'Manuscript'),
          bi('期刊', 'Journal'),
          'ISSN',
          bi('状态', 'Status'),
          bi('投稿日期', 'Date'),
          bi('备注', 'Notes'),
        ],
        ...state.history.map((r) => [r.label, r.name, r.id, status[r.status], r.date, r.notes]),
      ])
  }
}
document.addEventListener('click', async (e) => {
  try {
    const b = e.target.closest('button')
    if (b?.disabled) return
    if (b?.dataset.view) return await go(b.dataset.view)
    if (b?.hasAttribute('data-tier')) {
      filter().tier = b.dataset.tier
      filter().page = 0
      return await load()
    }
    if (b) return await action(b)
    if (e.target.closest('#tagbox')) $('#newkw').focus()
    const tr = e.target.closest('[data-journal]')
    if (tr && !e.target.closest('input')) await detail(tr.dataset.journal)
    if (e.target === box && !busy) {
      const r = box.getBoundingClientRect()
      if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) close()
    }
  } catch (err) {
    warn(err)
  }
})
document.addEventListener('input', (e) => {
  if (e.target.id === 'newkw') reqNo++
  if (docs.includes(e.target.id)) {
    if (['title', 'abstract'].includes(e.target.id)) detachExample(e.target.id)
    getInput()
    markChanged()
    $('#wc').textContent = lengthText(draft.abstract)
  } else if (e.target.id === 'atlasSearch') {
    query = e.target.value
    mapLimit = 60
    atlasResults()
  } else if (e.target.id === 'search') {
    filter().search = e.target.value
    filter().page = 0
    clearTimeout(textTimer)
    textTimer = setTimeout(() => load().catch(warn), 220)
  }
})
document.addEventListener('change', async (e) => {
  const el = e.target
  try {
    if (el.id === 'sort') {
      filter().sort = el.value
      filter().page = 0
      await load()
    }
    if (el.id === 'kind') {
      getInput()
      markChanged()
    }
    if (el.dataset.quick) {
      const id = el.dataset.quick
      if (el.checked && quickCompare.size >= 4) {
        el.checked = false
        return notify(bi('最多同时对比 4 本期刊', 'Compare up to 4 journals.'))
      }
      if (el.checked) quickCompare.set(id, result.rows.find((r) => r.id === id).name)
      else quickCompare.delete(id)
      $('#selectionTools').innerHTML = selectionTools()
    }
    if (el.dataset.pick) {
      const id = el.dataset.pick
      if (el.checked && picked.length >= 4) {
        el.checked = false
        return notify(bi('最多同时对比 4 本期刊', 'Compare up to 4 journals.'))
      }
      picked = el.checked ? [...picked, id] : picked.filter((j) => j !== id)
      $('#pickN').textContent = picked.length + '/4'
    }
    if (el.type === 'file' && el.files.length) {
      const f = el.files[0]
      el.value = ''
      if (el.id === 'refFile') {
        if (f.size > 480000) return notify(bi('请缩小文献文件', 'Use a smaller reference file.'))
        const t = await f.text()
        if ($('#refFile') !== el) return
        if (t.length > 160000 || t.includes('\uFFFD'))
          return notify(bi('请用 UTF-8 编码，限 16 万字符。', 'Use UTF-8 and up to 160,000 characters.'))
        $('#refText').value = t
      } else if (el.id === 'sheet') await importSheet(f)
      else await parseFile(f)
    }
  } catch (err) {
    warn(err)
  }
})
document.addEventListener('focusin', (e) => {
  if (isExample && ['title', 'abstract'].includes(e.target.id)) e.target.select()
})
document.addEventListener('focusout', (e) => {
  if (e.target.id === 'newkw' && e.target.value.trim()) changeKw()
})
document.addEventListener('keydown', (e) => {
  if (e.isComposing) return
  if (e.target.id === 'newkw' && ['Enter', ',', ';', '；', '，'].includes(e.key)) {
    e.preventDefault()
    changeKw()
  }
  if (e.key === 'Enter' && (e.metaKey || e.ctrlKey) && !box.open && view === 'match') {
    e.preventDefault()
    run().catch(warn)
  }
})
document.addEventListener('dragover', (e) => {
  e.preventDefault()
  $('#drop')?.classList.add('drag')
})
document.addEventListener('dragleave', (e) => {
  if (!e.relatedTarget) $('#drop')?.classList.remove('drag')
})
document.addEventListener('drop', (e) => {
  e.preventDefault()
  $('#drop')?.classList.remove('drag')
  const f = e.dataTransfer.files[0]
  if (!f) return
  if (box.open) return notify(bi('请先关闭对话框，或点击导入表格', 'Close this window or select Import.'))
  parseFile(f).catch(warn)
})
document.addEventListener('submit', (e) => e.preventDefault())
box.addEventListener('cancel', (e) => {
  if (busy) e.preventDefault()
})
async function init() {
  const [data, demos] = await Promise.all([api('init'), fetch('examples.json').then((r) => r.json())])
  meta = data.meta
  state = data.state
  examples = demos
  tree = await api('subjects')
  setLocale(state.locale)
  localize()
  draft = { ...blank(), ...demo(examples[0]), sampleIndex: 0 }
  sent = docCopy(draft)
  filters = initial()
  renderView()
  await load()
}
init().catch(
  (err) =>
    (main.innerHTML = `<div class="empty"><h2>${bi('载入失败', 'Could not load')}</h2><p>${esc(err.message)}</p></div>`)
)
