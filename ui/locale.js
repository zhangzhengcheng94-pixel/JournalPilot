// Interface language is independent of manuscript language and outlet filters.
export let locale = 'dual'
export function setLocale(value) {
  locale = ['zh', 'en', 'dual'].includes(value) ? value : 'dual'
  document.documentElement.dataset.lang = locale
  document.documentElement.lang = locale === 'en' ? 'en' : 'zh-CN'
}
export function bi(zh, en, glue = '  ') {
  return locale === 'zh' ? zh : locale === 'en' ? en : zh === en ? zh : zh + glue + en
}
export function pair(zh, en) {
  return locale === 'dual'
    ? `<span class="pair"><span lang="zh-CN">${zh}</span><span lang="en">${en}</span></span>`
    : bi(zh, en)
}
export function label(text) {
  if (typeof text !== 'string') return text
  if (translations[text]) return bi(text, translations[text])
  const item = text.match(/^第 (\d+) 行 · (.+)$/)
  if (item)
    return bi(
      text,
      'Row ' + item[1] + ' · ' + (translations[item[2]] || 'Check the template column and value.')
    )
  if (text.startsWith('数据源返回 HTTP')) return bi(text, 'The request failed. Local data is unchanged.')
  if (text.startsWith('操作失败')) return bi(text, 'Operation failed. Check your input or retry.')
  return text
}
export function casName(s = '') {
  return cas[s] ? bi(s, cas[s]) : s
}
const cas = {
  农林科学: 'Agriculture & Forestry',
  化学: 'Chemistry',
  医学: 'Medicine',
  历史学: 'History',
  哲学: 'Philosophy',
  地球科学: 'Earth Science',
  工程技术: 'Engineering',
  心理学: 'Psychology',
  教育学: 'Education',
  数学: 'Mathematics',
  文学: 'Literature',
  材料科学: 'Materials Science',
  物理与天体物理: 'Physics & Astrophysics',
  环境科学与生态学: 'Environment & Ecology',
  生物学: 'Biology',
  社会学: 'Sociology',
  管理学: 'Management',
  经济学: 'Economics',
  综合性期刊: 'Multidisciplinary',
  艺术学: 'Arts',
  计算机科学: 'Computer Science',
}
const translations = {
  '数据源暂时无法连接，仍可继续使用本地数据': 'Source unreachable. Local data remains available.',
  找不到期刊: 'Journal not found.',
  '无法解析，请检查文件格式和加密状态，或粘贴中英文摘要':
    'Check file type and encryption or paste the abstract.',
  '文档解压后过大，请改用纯文本或 CSV': 'This document expands beyond the limit. Use plain text or CSV.',
  筛选数值不能为负数或无穷大: 'Enter finite nonnegative filter values.',
  '文件不完整，请重新选择文件': 'Incomplete file. Select the file again.',
  '参考文献限 16 万字符': 'Limit the reference list to 160,000 characters.',
  '一次最多核对 500 条参考文献': 'Check up to 500 references at a time.',
  请检查输入格式: 'Check the input format.',
  'ISSN 格式或校验位错误': 'Invalid ISSN or check digit.',
  '同一期刊重复，请合并到一行': 'Use one row per journal.',
  年份须为四位数: 'Enter a four-digit year.',
  新刊需填写期刊名: 'A journal title is required for a new entry.',
  '中科院分区请填 1 到 4': 'CAS tier must be 1 to 4.',
  'JCR 分区与学科请逐项配对，多个用分号分隔':
    'Pair each JCR category with a quartile. Separate multiple values with semicolons.',
  请填写录用率和决定时间的来源: 'Provide a source for acceptance and decision statistics.',
  '录用率请填 0 至 100 的百分数': 'Enter a rate from 0 to 100.',
  没有可导入的期刊: 'No journal rows found.',
  请填写稿件信息: 'Enter manuscript information.',
  '题名中缺少可匹配的科研词项，请补充摘要与关键词': 'Add an abstract or subject-specific terms.',
  '没有识别到相关学科，请核对稿件内容并补全关键词': 'No subject match found. Add specific keywords.',
  '稿件过长，无法保存': 'Manuscript exceeds the storage limit.',
  有另一项数据更新正在进行: 'A data update is already in progress.',
  检索策略: 'Search strategy',
  纳入范围: 'Eligibility',
  偏倚或异质性: 'Bias or heterogeneity',
  独立核验: 'Independent checks',
  对照或基准比较: 'Control or benchmark',
  定量结果及不确定性: 'Estimates and uncertainty',
  多场景或跨期重复: 'Multiple settings or periods',
  外部或独立验证: 'Independent validation',
  研究材料: 'Source material',
  分析路径: 'Analytical approach',
  多视角或对照: 'Comparison or perspectives',
  反思与边界: 'Reflexivity or limits',
  前提与定义: 'Premises and definitions',
  论证或证明: 'Argument or proof',
  与既有工作对照: 'Prior work',
  边界或反例: 'Limits or counterexamples',
  '请补充中文或英文题名、摘要或具体的研究关键词':
    'Enter a title, abstract or specific terms in English or Chinese.',
  '未提取到足够的文字，扫描件请先识别文字，或粘贴摘要':
    'No readable text. Run OCR first or paste the abstract.',
  'PDF 已加密，请粘贴摘要': 'Encrypted PDF. Paste the abstract.',
  '已提取题名、摘要等信息，请核对后匹配': 'Check the extracted text before matching.',
  '未定位到 Abstract 标记，已截取开头，请手动核对': 'No abstract heading found. Check the opening text.',
  本地索引已更新: 'Local index updated.',
  '上游版本与本机一致，已核对两个分区文件': 'Both files have been checked. Your rankings are up to date.',
  '请使用 CSV 或 XLSX': 'Use CSV or XLSX.',
  '请使用 PDF、DOCX、TXT 或 Markdown 文件': 'Select a PDF, DOCX, TXT or Markdown file.',
  '请用模板表头，至少需要 ISSN 和年份': 'Include at least ISSN and Year using the template headings.',
  '已保存到“投稿记录 → 本机稿件”': 'Saved under Submissions → Local manuscripts.',
}
