# 刊向 · JournalPilot

[English guide](README.en.md)　·　**2.2.0**　·　[MIT 开源许可](LICENSE)

用中文、英文或混合稿件检索期刊，比较分区和证据，管理投稿记录。默认双语并列，右上角可单独切换中文或英文。**界面语言、稿件语言、期刊发文语言分别控制**。只在本机运行，选刊不会将稿件交给在线服务。程序不代投。

[下载 Windows x64](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-Windows-x64.zip) · [下载 Mac 苹果芯片版](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-macOS-arm64.zip) · [源码含模型](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/JournalPilot-2.2.0-source.zip) · [SHA-256](https://github.com/zhangzhengcheng94-pixel/JournalPilot/releases/download/v2.2.0/SHA256SUMS.txt)

**2.2 新版**　输入题名和摘要后，直接看候选刊发表过哪些相近论文，核对 DOI，勾选 2–4 本期刊横向比较。可以导入参考文献辅助排序。内置 **95,624 条题名，覆盖 16,917 本期刊**。在 26 学科的 520 篇留出题名中，原刊排进前十的数量从 69 篇增至 89 篇。[同类工具对照、分学科结果和复测方法](docs/COMPARISON.md)

公开包自带本地模型和期刊档案。中科院及 JCR 分区表需要在「数据管理」自行导入有权使用的表格，或按需联网获取。匹配分衡量选题接近度，不能换算成个人录用概率。

![刊向双语界面，虚构的公交出行示例](docs/preview.png)

## 学科地图与发文语言

- 整理了 [OpenAlex 学科体系](https://openalex.org/aboutness/viewer) 的 4 个领域、26 个学科、252 个子学科和 4,516 个研究主题。中文学科和子学科由项目整理，研究主题采用本地 Qwen3-4B-Instruct-2507 辅助翻译并校正部分术语。译名可能有误，英文名称和原始 ID 一并保留。学科地图对应 OpenAlex 的分类，与高校专业目录、中科院大类和 JCR 学科分别管理。
- 在 **学科** 页面可搜“法学”“叙事”“图论”或英文名称，点进方向后查看期刊或限定当前匹配。4,405 个主题有直接期刊关联。另 111 个保留零计数，加载本地模型后可查阅语义相近的主题。Bioengineering 与 Radiological and Ultrasound Technology 在本次分类中没有直属主题，分别用组织工程、医学影像相关主题作为浏览入口，页面会注明。
- 2026 年 12 月 25 日快照包含 31,422 条来源档案。6,843 条含中文名或中文别名。期刊库可以按刊名、已有别名、ISSN、出版机构、学科或研究主题检索。多种名称来自元数据，可能包括旧名、拼音和简称。投稿时以 ISSN 和官网为准。
- **发文记录** 依据 OpenAlex 识别为中文或英文的 article、review，时间为 2021 年 1 月 1 日至 2026 年 12 月 25 日，按主来源统计。某语言至少 3 条时进入该筛选，中文有 1,092 条期刊档案，英文有 23,263 条，存在重叠。中文刊和部分人文方向的公开数据覆盖较弱。没有记录不能排除该语言。历史记录也无法证明期刊仍在出版或当下接受该语言。近年无活动依据的补充档案会降低排序权重。
- 默认查全部收录类型，包括未核实的记录。需要 SCI 范围时选择 **筛选 → 收录类型 → SCIE**。SSCI、AHCI 和 ESCI 可单选。首次使用请核对数据年份和期刊政策。

## Windows 与 Mac 使用方法

**Windows 10 / 11 x64** 请完整解压到本地短路径，双击 **JournalPilot.exe**。自带 Python 和离线模型。保持控制台打开，在默认浏览器中使用。输入 R 再回车可重开页面，直接回车结束本地服务。应用未做商业代码签名。若“数据管理”显示引擎仅使用关键词，可检查 [微软 VC++ x64 运行库](https://learn.microsoft.com/zh-cn/cpp/windows/latest-supported-vc-redist) 后重启。详见 [启动说明](windows/START.txt)。

如果拿到的是 Apple Silicon 应用，请双击 **刊向双语版.app**。应用包含 Python、离线模型和网页界面，平时无需终端、API 密钥或外部模型服务。关闭窗口即结束当前本地服务。此构建在 macOS 26 的 Apple Silicon 设备上实测，使用本机临时签名，未经 Apple 公证。转发后若系统不信任该构建，可审阅源码并自行构建。

1. 首屏是虚构的城市公共交通示例。示例菜单共 29 组，覆盖 26 个学科，支持分别载入中文、英文或中英双语。点垃圾桶新建空白稿，或拖入自己的 DOCX、文字版 PDF、TXT、MD。直接替换示例题名或摘要时会清除其他示例字段。导入会尝试定位摘要、关键词、引言和对应英文标题，成功时可自动初筛。请核对读取的内容。扫描件请先识别文字。
2. 也可以粘贴中文、英文或中英对照的题名、摘要和关键词。关键词用逗号、分号或回车分隔。点击 **开始匹配** 或按 ⌘ Enter。首次填写时建议保留自动识别文种。只提供题名时将标为初筛。
3. 点 **评估依据** 核对主题和研究设计线索。自动识别可能误读否定句或引言，请按真实研究勾选。可分别关闭语义模型或个性化排序。
4. 在 **筛选** 中选收录、分区、大类、具体 JCR 学科、影响因子、OA、费用上限或已知全刊录用率。指定 JCR 学科后，按该学科筛选。右上角可切换到主投优先。推荐列表在筛选后最多显示 100 本，期刊库可独立查找全部记录。
5. 点 **相近题名** 或 **推荐依据**，核对共同主题、年份和 DOI。可以复制选刊依据，内容不含摘要。点「有相近题名」只查看当前入围名单中有相近论文的刊物。切换影响因子、费用等排序不会换掉入围期刊。直接勾选 2–4 本横向比较，或收藏后再比。**导出** 支持 Excel 可读的 CSV 和离线 HTML 报告。
6. 可在稿件页 **导入参考文献**，选择 UTF-8 编码的 RIS、BibTeX，或每行一个刊名、ISSN 或 DOI。一次最多 500 条，DOI 只查本地。确认结果后，引用过的已有候选获得 3–5 分的排序调整。匹配分和分区不变。新列表会替换旧列表。换稿请清空稿件。
7. 在期刊详情记录投稿。**投稿记录** 可修改状态、保存备注和导出。记录同一轮投稿时请更新原条目。单独点击稿件旁的保存按钮，才会把题名、摘要等文本保存到本机稿件中。附件本身不会保存。

## 数据更新

- **新设备** 首次打开就能离线做主题匹配。分区快照独立保存，分享的安装包和源码中不含 JCR 或中科院分区表。可在 **数据管理 → 更新分区** 取回可访问的第三方快照，或导入有权使用的本地数据。
- **分区** 按纸刊及电子 ISSN 关联。检查 [ShowJCR](https://github.com/hitfyd/ShowJCR) 仓库，分别选取 JCR 和 FQBJCR 数字年份最高的兼容文件。两张表完成下载、结构和行数检查并重建索引后才替换当前快照。网络失败保留原版。装有旧版时可切换回上一份。其他机构的分区不会标为中科院分区。
- **逐刊更新** 在期刊详情点“联网更新本刊资料和题录”，仅按期刊的 OpenAlex 编号请求公开元数据及最多 100 条近年中英文论文题录。若来源限流，可继续使用已有缓存。发文语言记录、内置别名、主题分类和离线向量随软件版本更新。内置全刊统计是查询时的快照，可用自有表格更新。
- **自行修订** 点击“下载模板”，使用 CSV（UTF-8 或 GB18030）或 XLSX 第一张表，导入前可预览。每本刊一行，ISSN 和四位年份必填，新刊还需要期刊名。已填字段覆盖该刊对应字段，留白沿用基础数据。再次导入同刊会整行替换上次修订。移除修订恢复基础数据。未匹配到的新增刊建议补充收录类型、学科和中英文主题词。
- **程序升级** 退出后更换应用包。在相同账号下启动时会读取原有个人目录。不自动下载或执行代码。

### 导入字段

可使用下载模板的双语表头，也可选用任一语言的列名。可删除不用的可选列。

| 字段 | 填法 |
|---|---|
| ISSN、年份 | 每行一个真实 ISSN，含校验位，例为 0308-8146。年份使用四位数字 |
| 期刊名、收录、主题词 | 中英文刊名均可，收录可用 SCIE、SSCI、ESCI、AHCI。主题词用分号隔开 |
| 中科院大类、中科院分区、Top、综述刊 | 大类名称，分区 1 至 4。是否类字段填“是”“否”或 Yes、No |
| JCR学科、JCR分区、影响因子 | 多个学科与 Q1 至 Q4 分区逐项对应，用英文分号隔开。影响因子填数字 |
| OA、APC_USD | OA 表示全开放获取。APC 填美元数值，未知留空 |
| 期刊录用率%、首决定中位天数、来源 | 百分数填 0 至 100 的数值。首次决定时间按天。任一统计值需填来源，建议填出版社公开页网址。两项均以本行年份为导入年份 |

## 如何读懂建议

**期刊分区反映刊物在某一分类和年度的位置。稿件自身没有官方分区。** 页面按推荐优先级选取最多 8 本主投候选，显示这些期刊的中科院大类分区众数和 JCR 相关学科分区众数。两项分别统计，可能来自不同期刊。没有主投候选时用主题分较高的候选说明其分布，不设强制推荐。

**匹配分** 由多语 MiniLM 语义检索、中文相邻字和双语术语表、英文归一化词项、词组、刊名和历史发表主题分布共同决定。相同研究对象可能对应不同读者群。分数按当前查询的最佳匹配缩放，跨稿件比较没有统计意义。详情中的命中词包含归并后的词形。刊名语义与相近论文会参与排序。每刊取前三篇题名按权重递减汇总，限制总贡献。没有相近题名时，仍然可以依据主题找到该刊。

**投稿建议** 综合主题分、中科院分区、JCR 学科位次和四项研究设计线索。研究论文检查对照、定量结果、跨场景重复及外部验证等表述。综述检查检索、纳入、偏倚与独立核验。质性和人文稿检查材料、分析路径、比较与反思，理论稿检查前提、论证、对照与边界。可手动指定稿型并更正线索。程序不读懂全文逻辑，无法核定原创性、数据真实性、外审质量或是否接受约稿。系统未自动检查实时预警名单、撤稿记录或最新征稿政策。

- 主题分低于 48 的候选提示待核对。分区不全时可能显示待定。
- 按线索数 0–4 项，冲刺参考线取学科前 32%、24.5%、16%、9.5%、5.5%。位次优先使用所选学科的排名与总数，缺排名时用分区中点。Top 且不足三项或中科院 1 区且不足两项也会归入冲刺。
- 分区位置落后该参考线至少 31 个百分点，或大类 3–4 区且学科位次靠后，列为备选。其余列为主投。阈值为软件规划规则，尚未按投稿结果校准。
- 自由反馈按同主题同刊加减 4 分。个人投稿记录对同主题同刊的编辑拒稿、修回、录用分别调整 −2、+1、+2 分，累计最多 ±6 分。原始匹配分不变。可以关闭调整或删除反馈，模型权重不会自行改写。
- 录用率数据分成出版方的全刊统计与个人历史两类。内置 27 本刊的公开统计，各条均附查询日期、ISSN 和出版社链接。首次决定包含可能发生的编辑拒稿。本机同刊满 10 条已决记录才展示个人录用比例及 95% Wilson 区间。计算只纳入录用、编辑拒稿和外审拒稿。两类统计都不能给出这篇稿件的真实录用概率。

## 数据与许可

- 本项目原创代码、界面和文字采用 [MIT License](LICENSE)。图标来自 [Lucide](https://lucide.dev/)，见 [图标许可](ui/LICENSE-lucide.txt)。列表的彩色刊物缩略图由程序绘制，仅供辨认。
- [OpenAlex 开放元数据](https://help.openalex.org/access/pricing/) 使用 CC0。2026-12-25 整理 31,422 条来源记录、4,516 个主题，以及 114 本刊供浏览的 11,400 条题录。2.2 的离线检索索引整合了 [OpenAlex 数据镜像](https://huggingface.co/datasets/hilbium/openalex-works) 和既有样本，共 95,624 条。两份样本有重叠。内置题录大部分为英文，中文稿可以跨语种检索。元数据为不完全快照，不能据此认定期刊当前被收录或核实 APC 报价。[期刊来源字段说明](https://help.openalex.org/data/sources/)
- 离线模型来自 [sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2)，使用 Apache-2.0。原始权重和词表未修改，版本与来源见 [模型说明](data/minilm/NOTICE)。模型只在本地推理，不需要在线模型账号。
- 全刊统计的逐条链接在 [decisions.json](data/decisions.json) 中，例如 [Soil Use and Management](https://bsssjournals.onlinelibrary.wiley.com/journal/14752743) 和 [Journal of Food Science](https://ift.onlinelibrary.wiley.com/journal/17503841)。网页可能滚动更新，查询日期不等同于统计年份。请以出版方说明为准。
- 中科院文献情报中心期刊分区表和 Journal Citation Reports（© Clarivate）不属于本项目 MIT 许可。第三方整理数据可能有误差，仅供个人参考，不要公开传播本地分区表或含相关指标的导出文件。正式投稿前请复核 [中科院分区表](https://www.fenqubiao.com/landing.html)、[JCR](https://jcr.clarivate.com/)、[Web of Science 收录名单](https://mjl.clarivate.com/) 及期刊作者指南。[Clarivate 的分区算法说明](https://supportcenter.clarivate.com/s/article/Journal-Citation-Reports-Quartile-rankings-and-other-metrics?language=en_US)

## 隐私与迁移

- 只监听随机端口的 `127.0.0.1`，启动时使用随机会话令牌。不要转发含令牌的本地链接。默认无遥测，分析时不访问外网。更新数据或打开外链会访问对应网站。
- macOS 个人目录位于 `~/Library/Application Support/JournalPilot/`。Windows 使用 `%LOCALAPPDATA%\JournalPilot`，Linux 使用 `$XDG_DATA_HOME/JournalPilot` 或 `~/.local/share/JournalPilot`。可通过环境变量 `JOURNALPILOT_HOME` 指定其他目录。
- `workspace.json` 保存主动保存的稿件、收藏、偏好和投稿记录，未加密。`custom.json.gz` 是自有修订，`updates.json.gz` 是逐刊更新。`ranks.json.gz` 和 `ranks.json.previous.gz` 分别是分区快照及上一版。关闭应用后再备份或迁移。请勿将这些文件放入公开仓库。
- 单份文稿限制 25 MB。PDF 仅读前四页，DOCX 仅读靠前的段落。自动提取可能受分栏、标题格式或扫描图片影响。建议只打开可信文件。

## 从源码启动

建议使用 Python 3.12。Releases 的 `JournalPilot-2.2.0-source.zip` 内已含离线模型，GitHub 自动生成的 Source code 归档不含权重。为便于代码托管，Git 忽略超过 100 MB 的 ONNX 权重。如果从 Git 克隆，安装依赖后用虚拟环境执行 `python tools/download_model.py`，从固定版本下载并校验。已有正确文件时只做离线校验。需要联网安装一次依赖，之后可断网运行。Mac 和 Linux 可在源码目录执行

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

Windows 可在 PowerShell 中执行

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

程序会打开本地浏览器。用 Ctrl+C 停止服务。未装 NumPy、Tokenizers 或 ONNX Runtime 时仍可进行关键词匹配，可在“数据管理”检查使用的引擎。浏览器版与 Mac 版共用个人目录，请避免同时编辑。Windows x64 包在 Mac 的 Wine 兼容环境运行过，未在原生 Windows、Linux 或 Intel Mac 上实测。

## 开发与复核

在 Python 虚拟环境中执行以下命令。第一项不需要网络或本机分区表，后两项需要预先装好分区快照。

```bash
python -m unittest discover -s tests -v
PYTHONPATH=. python tests/retrieval_check.py --lexical
PYTHONPATH=. python tests/retrieval_check.py
```

本机已通过 44 项自动化测试，另测了 29 组虚构双语稿件、页面导入、核对相近论文、参考文献去重、对比、导出及异步操作。使用 `python tests/benchmark.py --panel all --fields` 可在不加载分区表的情况下复测两组题名和中英示例。520 篇均衡样本和 550 篇 Crossref 样本原刊进入前十的数量分别为 89 和 95。另用同一份本地分区快照对 109 本 SCIE 样本刊回查，关键词版 85/436，语义混合版 176/436。后者题录较密，学科不均。详见[测试范围、结果与局限](docs/COMPARISON.md)。

macOS 构建需要 Xcode 命令行工具。在源码目录执行

```bash
python3 -m venv .build
.build/bin/python -m pip install -r requirements-build.txt
PYTHON="$PWD/.build/bin/python" bash mac/build.sh
dist/刊向双语版.app/Contents/MacOS/JournalPilot --smoke-test
```

`main.py` 负责本地服务和个人状态，`catalog.py` 负责数据关联与更新，`manuscript.py` 负责稿件提取，`matcher.py` 负责候选与投稿分组，`semantic.py` 负责离线向量。`evidence.py` 负责相近论文，`references.py` 负责参考文献。修改内置主题词表后运行 `python semantic.py` 重建主题向量。修改刊名或题录后运行 `python tools/build_vectors.py` 重建对应索引。`ui/` 为原生 HTML、CSS、JavaScript，`mac/` 为 WebKit 外壳及打包脚本。


### 打包 Windows x64

使用 Python 3.12 及 Go 1.24 或更高版本。安装 certifi，运行 `python windows/build.py`。可在 macOS 交叉编译。构建脚本核对模型、官方嵌入式 Python 与 Windows 依赖的 SHA-256，仅复制清单内的应用文件。没有随包附送系统级微软运行库。详情见 [Windows 构建与验证](windows/README.md)。

可选浏览器测试安装 Playwright 和 Chromium 后运行 `python tests/browser_check.py`。测试使用临时个人目录及虚构文稿。

## 核对与维护

`data/subjects.json.gz` 存储英文名、中文名、上级分类 ID。可根据原始 ID 校正中文译名，保留英文键和层级关系。`data/phrases.txt` 每行一组中文术语与英文检索词。`data/profiles.json.gz` 的 sources、supplement 分开保存已有与补充来源，按 ISSN 合并，优先保留已有记录标识。otherTopics 是对稀疏主题补查的文献分组，统计范围可能与来源主题不同。离线模型和主题标签说明见 [NOTICE](data/minilm/NOTICE)。

学科词表和模型权重随软件版本发布。分区、单刊资料和表格可通过应用更新，软件本体没有静默更新或后台联网。详细操作见英文指南或应用内帮助。
