# 刊向 JournalPilot 2.2.0 · 选刊工具对照与复测

2026-12-26 · [项目主页](https://github.com/zhangzhengcheng94-pixel/JournalPilot) · [English summary](#english-summary)

**这份报告回答两个问题。** 用户凭什么判断一本期刊值得细读？相同题名交给前后两个版本时，实际发表该论文的期刊能否排到前面？

## 六个同类工具带来的改动

逐项阅读产品说明和开源项目文档。没有把私人稿件发给第三方，也没有用其他产品自报的成绩做横向排行。外部说明可能随产品更新而变化。

| 工具与资料 | 值得借鉴的做法 | 刊向的选择 |
|---|---|---|
| [JANE · 方法说明](https://jane.biosemantics.org/faq) | 先找 50 篇相似文献，再把同刊相似度合并 | 在本地先找论文，再按刊合并。越靠后的样本贡献越小，避免同刊多条样本累加过高 |
| [WhichJournals · 推荐方法](https://whichjournals.com/zh/suggest/) | 综合关键词、主题和题名检索，给出示例 DOI 和可复制的说明 | 综合期刊主题、刊名语义、论文题名。点「复制依据」可带走主题和最多 3 条 DOI，不复制摘要、个人参考文献或分区表 |
| [Elsevier Journal Finder · 官方帮助](https://www.elsevier.support/publishing/answer/how-can-i-find-the-right-journal-for-my-paper-in-journal-finder) | 分开提供摘要匹配与期刊检索，展示期刊层面的审稿和录用指标 | 保留独立期刊库。直接在推荐页勾选 2–4 本，比较主题、论文、分区、费用和可用的出版方统计 |
| [LetPub · 智能期刊推荐助手](https://letpub.com.cn/index.php?page=aitools_journal_selector) | 把摘要内容及投稿偏好放在同一决策流程 | 先按硬条件筛选，再留推荐优先级最高的 100 本。之后按 JIF、费用或证据排序，入围集合不变 |
| [PaperSelect · 项目说明](https://github.com/Moyu-xin/paperselect) | 按多种指标查看期刊，跟踪投稿经历 | 支持按相近论文和引用次数整理同一名单。个人历史保存在本机，缺失的统计不作零处理 |
| [sci-AIselect · 项目说明](https://github.com/douxy1994/sci-AIselect) | 汇总多项依据，按投稿难度组织候选刊，提示检查出版政策 | 让用户核对共同主题、稿型、公开题录、分区年份和期刊主页。实时预警、征稿要求和分区授权仍需另行核实 |

## 用一个例子核对推荐

打开内置的虚构示例「城市公共交通与就业可达性」。它讨论晚班地铁与通勤机会。点入 *Transportation Research Part A: Policy and Practice* 的「相近题名」，可以看到一篇讨论[公交旅行时间体验的论文](https://doi.org/10.1016/j.tra.2025.104840)。这条题录支持读者群可能重合。稿件关心的就业机会与该文的出行体验是两个不同结局，还需核对该刊是否接受这类可达性研究。

![虚构稿件的推荐依据面板，展示共同主题和相近题名](proof.png)

- 在「导入参考文献」中粘贴 RIS、BibTeX，或每行输入一个完整刊名、ISSN 或 DOI。核对期刊后才应用。程序最多处理 500 条，单独的 DOI 只查本地缓存。重合的 DOI 或同刊相同规范化标题按一篇处理。只有刊名或 ISSN 时，同刊只算一次。标识冲突或无法唯一确认的记录跳过。
- 确认后的每刊加分为 `min(5, 引用次数 + 2)`，没有引用时加 0。只调推荐顺序，不能拉入原本不匹配的刊物。引用不改变原始匹配分或期刊分区。选择另一篇稿件时请清空或重新导入。主动保存的草稿仅为引用保留期刊 ID 和次数。
- “有相近题名”只筛当前候选。每刊最多展示 4 条，未找到可能因为抽样稀疏。CSV 包含相近题名、DOI 和引用调整。HTML 报告附相近论文链接，报告标题可能包含本稿题名。转发前请核对隐私和数据使用权限。

## 前后版本在同一批题名上的表现

只传题名，不传摘要、作者、DOI、刊名或参考文献。关闭个性化调整。统计原刊进入前 K 名的**题名数**，找不到也计入分母。原刊只是一个已知可行去向，可能有多本同样合适的期刊。下面的比例不能解释为投稿命中率、审稿通过率或接受概率。

| 样本与版本 | 前 1 | 前 5 | 前 10 | 前 20 | 前 50 | 前 100 |
|---|---:|---:|---:|---:|---:|---:|
| 26 学科 · 520 篇 · 2.1.0 | 10 | 38 | 69 (13.3%) | 99 | 155 | 212 |
| 26 学科 · 520 篇 · 2.2.0 | 23 | 57 | **89 (17.1%)** | 131 | 192 | 242 |
| Crossref · 550 篇 · 2.1.0 | 13 | 53 | 70 (12.7%) | 100 | 158 | 212 |
| Crossref · 550 篇 · 2.2.0 | 19 | 67 | **95 (17.3%)** | 140 | 197 | 264 |

- 520 篇中新增 36 篇进前十，同时有 16 篇跌出前十，净增加 20 篇。26 个学科中 13 个上升、11 个持平、2 个下降。每个学科只有 20 篇，单条记录即可改变 5 个百分点。
- Crossref 另抽的 550 篇新增 32 篇进前十，7 篇跌出前十。两组均未加载本机分区表或个人修订。开发机同组 520 篇热运行时，单次匹配和取回名单的中位用时约从 28 毫秒升至 67 毫秒。机器负载会影响速度。
- 兼容性复测沿用 109 本 SCIE 样本刊、每刊 4 条题名和本机 2025 分区快照。旧版与新版语义混合检索分别为 78/436 和 176/436，关键词模式分别为 68/436 和 85/436。该组期刊每刊另有较多题录、学科分布不均，且有 SCIE 范围限制，不能外推到全部期刊。
- 内置 29 组中英对照的虚构示例，两个版本的每组前十均有共同期刊。每组前十重合期刊数的中位数从 7 本升至 8 本。这只描述两种语言的结果一致性。这里没有用真实中文投稿结局验证排序。

### 各学科前十命中数 / Top 10 by field

按来源档案首个主题所属 OpenAlex 学科分组。每行分母均为 20。工程和护理在两版都未命中，化学和地球科学有回落。小样本适合发现问题，无法用于判定某学科的整体效果。

| 学科 / Field | 2.1.0 | 2.2.0 | 变化 / Change |
|---|---:|---:|---:|
| 农业与生物科学 / Agricultural and Biological Sciences | 0 | 4 | +4 |
| 艺术与人文学科 / Arts and Humanities | 1 | 3 | +2 |
| 生物化学、遗传学与分子生物学 / Biochemistry, Genetics and Molecular Biology | 1 | 4 | +3 |
| 商业、管理与会计 / Business, Management and Accounting | 6 | 6 | 0 |
| 化学工程 / Chemical Engineering | 5 | 5 | 0 |
| 化学 / Chemistry | 6 | 5 | -1 |
| 计算机科学 / Computer Science | 4 | 4 | 0 |
| 决策科学 / Decision Sciences | 4 | 4 | 0 |
| 地球与行星科学 / Earth and Planetary Sciences | 7 | 5 | -2 |
| 经济学、计量经济学与金融学 / Economics, Econometrics and Finance | 0 | 2 | +2 |
| 能源 / Energy | 3 | 3 | 0 |
| 工程学 / Engineering | 0 | 0 | 0 |
| 环境科学 / Environmental Science | 4 | 5 | +1 |
| 免疫学与微生物学 / Immunology and Microbiology | 0 | 1 | +1 |
| 材料科学 / Materials Science | 0 | 3 | +3 |
| 数学 / Mathematics | 3 | 4 | +1 |
| 医学 / Medicine | 3 | 3 | 0 |
| 神经科学 / Neuroscience | 4 | 4 | 0 |
| 护理学 / Nursing | 0 | 0 | 0 |
| 药理学、毒理学与药剂学 / Pharmacology, Toxicology and Pharmaceutics | 2 | 3 | +1 |
| 物理学与天文学 / Physics and Astronomy | 4 | 5 | +1 |
| 心理学 / Psychology | 4 | 5 | +1 |
| 社会科学 / Social Sciences | 3 | 4 | +1 |
| 兽医学 / Veterinary | 2 | 2 | 0 |
| 口腔医学 / Dentistry | 2 | 2 | 0 |
| 卫生专业技术 / Health Professions | 1 | 3 | +2 |

## 取样、排序和局限

1. [OpenAlex 开放元数据](https://help.openalex.org/access/pricing/) 的 [CC0 镜像及版本](https://huggingface.co/datasets/hilbium/openalex-works/tree/d19ea5d16cdf29a9b281a4a626702d1d8be07e3e) 截止到 2026-01-14。使用按文件名排列、从 0 编号的 0–20 号 Parquet 分片，跳过 1、3。限 2020–2025 年、标记为中文或英文的 article 和 review，移除当时标注的撤稿、附属内容、缺 DOI 或难以辨认的记录，要求主来源已有关联。快照难以反映后续撤稿或更名。
2. 按固定种子 4271 分学科抽取含英文常用词、长度至少 50 字符且不直接含刊名的候选题名。每个学科的 10 篇用于开发，另 20 篇用于复测。520 篇来自 520 个不同来源。排序权重在 260 条开发题名上比较后确定。两组题名都从排序用题录库中排除。
3. 每刊从该镜像优先保留较新题名，最多 10 篇，其中优先保留最多 3 条含汉字的题名。再加入旧版 114 本刊样本中符合条件的记录，逐刊保留前 4 条不进入打分。按规范化题名和 DOI 去重，共 95,624 条，涉及 16,917 个来源。旧版 11,400 条浏览题录与之重叠，不能直接相加。95,624 条中只有 100 条含汉字。中文稿主要借助多语模型跨语言找英文题录。
4. [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/rest-api-filters/) 按出版日期抽取 2023–2026 年期刊论文元数据，按 ISSN 唯一关联，去掉更新通知、重复或已用题名和 DOI，保留 550 条，涉及 446 个来源、25 个学科。按日期取样和英文词筛选会造成偏倚。
5. [排序代码](https://github.com/zhangzhengcheng94-pixel/JournalPilot/blob/v2.2.0/matcher.py) 使用主题相关性、刊名语义、主题发文历史、有限的活动量加权和相近论文。相近题名按刊聚合，前三条依次乘 1、0.5、0.25，合计封顶后再乘 0.75。同题名排除，缺样本不直接扣分。题录充分的期刊仍可能更占优势。520 本受测刊中有 502 本在新索引中有其他题名。一般的期刊主题统计也可能包含测试论文的贡献。这是留出题名的回查，未做时间隔离或未见期刊的盲测。
6. 排序不使用论文原刊标签作为输入。测试文件中保留 DOI 和来源 ID 以便核实。试验没有评判盲审质量、创新性、学术规范或真实稿件接受结果。两个公开题名组和相应去重检查都随源码提供。

## 复测方法 / Reproduce

使用含模型的 [2.2.0 源码包](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/tag/v2.2.0) 和 [2.1.0 源码包](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/tag/v2.1.0)。依照 README 安装依赖，两个源码文件夹并排放置。进入 2.2.0 文件夹执行下列命令。前两条以同一脚本和数据分别调用新版与旧版，不读取个人分区或反馈。

```sh
python tests/benchmark.py --panel all --fields
python tests/benchmark.py --panel all --fields --engine ../JournalPilot-2.1.0
python -m unittest discover -s tests -v
```

[均衡样本](https://github.com/zhangzhengcheng94-pixel/JournalPilot/blob/v2.2.0/tests/balanced.json) · [Crossref 样本](https://github.com/zhangzhengcheng94-pixel/JournalPilot/blob/v2.2.0/tests/crossref.json) · [评测脚本](https://github.com/zhangzhengcheng94-pixel/JournalPilot/blob/v2.2.0/tests/benchmark.py)

## English summary

The comparison above reviews public descriptions of six tools. JANE motivated journal-level aggregation of article similarity. WhichJournals informed the DOI examples and copyable rationale. Elsevier, LetPub, PaperSelect and sci-AIselect informed the separation of search, publication constraints, comparison and submission planning. No private manuscripts were submitted to other services. Only JournalPilot versions were benchmarked.

Version 2.2 retrieves local title evidence, resolves references offline, and lets users compare two to four journals directly. A confirmed journal gets a 3–5 point priority adjustment only. The fit score and official tiers stay unchanged. Ranking changes after alternative sorts are restricted to the eligible shortlist. Missing titles are common. The index contains 95,624 deduplicated records across 16,917 venues, with just 100 titles containing Han characters. Chinese queries use multilingual retrieval.

The known venue appeared in the first ten for 89/520 titles across 26 fields, up from 69/520. On a separate Crossref sample it appeared for 95/550, up from 70/550. Both panels excluded the exact titles and DOIs from the scoring corpus. The field table includes regressions. Historical publication statistics may still reflect these articles, and 502 of the 520 venues have other titles in the index. The older 436-title SCIE check had unusually dense coverage. These retrospective tests do not predict acceptance or establish superiority over other tools.

To reproduce, unpack both source bundles with the model, install dependencies and run the commands above from the newer directory. No personal rankings, feedback or network access are needed for the two public panels.
