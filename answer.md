# 化妆品功效检测报告数据标准化方案

应聘岗位：数据工程师  
场景：多机构、多版式、非结构化化妆品功效/皮肤测试报告标准化  
交付形式：Markdown 文档 + 可运行核心原型

---

## 0. 解题思路：不要只做“PDF 抽字段”，要做“可追溯的功效证据标准化”

这道题表面是在问 OCR、表格识别、字段映射，实际考的是三个能力：

1. 能否识别不同机构报告背后的稳定业务结构；
2. 能否把非结构化文本、表格、图片结果转成可计算的数据模型；
3. 能否让标准化结果可验证、可追溯、可扩展，而不是一次性脚本。

我的方案采用“证据优先”的数据工程思路：每一个标准化字段都必须保留原文、页码、区域、抽取置信度和转换规则。最终交付不是一张扁平 Excel，而是一个可持续迭代的标准化数据资产：

- `report`：报告级元数据；
- `sample`：样品/委托方/批次；
- `study_protocol`：测试目的、依据、受试者、环境、仪器；
- `indicator_ontology`：指标本体和同义词，例如“皮肤经表皮水分流失 TEWL 值”和“经皮失水率 TEWL”；
- `observation_fact`：统一后的长表结果，一行代表“某报告、某样品、某指标、某时间点、某组别”的一次观测；
- `extraction_trace`：每个值来自哪一页、哪个表格/段落、原始文本是什么。

这样做的优势是：即使后续遇到新机构、新格式、新指标，也主要是补充模板、同义词和校验规则，而不是重写整套系统。

---

## 1. 模式识别

### 1.1 样本来源与选择说明

我选取了 3 份公开可访问样本，覆盖文本型 PDF、扫描型 PDF、长版人体功效/皮肤仪器测试报告。严格的“化妆品原料公司内部功效报告”通常不会完整公开，因此这里选用公开的同类功效评价/皮肤仪器测试报告来分析版式和字段模式。

| 序号 | 机构 | 样本 | 公开来源 | 版式特点 | 用途 |
|---|---|---|---|---|---|
| R1 | SGS 通标 | `GZCPCH25001949-01_CN`，样品“皙之密 焕活安瓶液”，2025-05-21，30 页 | [PDF](https://bwlchina.com/Upload/Template/yizhu/Files/202509/dfc07da5-28a6-445c-9492-89808f1422c4.pdf) | 文本型 PDF，包含样品信息、评估要求、仪器评估、自我评估、统计分析、附录 | 适合分析“长版功效评估报告”的层级结构 |
| R2 | CTI 华测 | `A2190104206101001C`，样品“Beauté の Hee 面膜仪”，2019-05-15，17 页正文 | [PDF](https://www.facehelper.jp/img/data_ch.pdf) | 文本型 PDF，目录清晰，含测试区域、时间点、描述性统计、变化值和 P 值 | 适合分析保湿功效的结果表结构 |
| R3 | PONY 谱尼 | `MSEPCHUG6541947R7`，样品“高透活肌技术热水器”，2024-12-09，扫描型 PDF | [PDF](https://report.ponytest.com/doc/MSEPCHUG6541947R7.pdf) | 扫描件，封面/声明/目录/结果页均为图片；每个指标一页左右，含均值、变化率、P 值、图表和结果解释 | 适合分析 OCR、版面识别、扫描表格难点 |

补充参考：标准化结果的合规口径可参考国家药监局《[化妆品功效宣称评价规范](https://www.nmpa.gov.cn/xxgk/fgwj/xzhgfxwj/20210409160321110.html)》，尤其是功效宣称、评价依据、人体功效评价、消费者使用测试、实验室试验和文献资料之间的关系。

### 1.2 报告结构模式分析

| 信息模块 | SGS 样本 | CTI 华测样本 | PONY 谱尼样本 | 标准化意义 |
|---|---|---|---|---|
| 封面/首页 | 报告编号、报告日期、样品名称、委托单位、机构名称 | 报告编号、样品名称、委托单位、检测类型、机构名称 | 报告编号、样品名称、委托单位、二维码、盖章 | 形成 `report`、`sample`、`applicant` 基础实体 |
| 声明/质量声明 | 报告涂改、样品真实性、宣传限制等声明 | 报告质量声明和使用限制 | 声明、防伪说明、复测规则、保密说明 | 可作为 `legal_notice` 存档，通常不参与指标计算 |
| 目录 | 有章节目录，分评估结果、方法、受试者信息、统计分析、附录 | 目录清晰，列出概要、基本信息、测试情况、结果、附录 | 扫描目录，列出试验目的、依据、样品、受试者、仪器、指标、环境、过程、统计、结果、附件 | 目录可用于章节定位和模板分类 |
| 样品信息 | 样品名称、批号/生产日期、保质期、生产商、数量规格 | 样品名称、样品类型、型号 | 样品名称、编号、规格、商标、批号/限期、样品数量、状态 | 形成 `sample` 维表；注意有的字段为空或以“—”表示 |
| 委托方/申请方 | 客户名称、客户地址、委托单位 | 委托方信息 | 送检单位和地址、申请企业、境内责任人等 | 名称不同但语义相同，统一为 `applicant_name`、`applicant_address` |
| 测试周期/日期 | 样品接收日期、样品评估时间 | 起始日期、结束日期 | 到样日期、测试日期、签发日期 | 统一为 `received_date`、`test_start_date`、`test_end_date`、`issue_date` |
| 测试目的/评估要求 | 修护、保湿、舒缓、紧致、抗皱、消费者使用评估 | 观察面膜仪是否促进肌肤对面膜成分吸收，保持保湿功效 | 连续使用 14 天、28 天后观察长效功效 | 统一为 `claim_effects` 和 `study_objective` |
| 测试依据/方法 | 协议方案 | QB/T 4256-2011 化妆品保湿功效评价指南 | 参考国内外行业/学术资料，附参考文献 | 统一为 `reference_method`，保留原始依据文本 |
| 受试者信息 | 32 名亚洲成年敏感皮肤受试者，年龄 41-54 岁；附有效人数 | 33 名女性，年龄 22-33 岁；筛选标准、退出标准 | 30 例女性，30-50 岁，皮肤干燥粗糙无光泽等；纳入/排除标准 | 形成 `subject_cohort`，用于判断评价样本量和适用人群 |
| 测试部位/组别 | 面部，测试样品前后对比 | 前臂内侧，空白对照区、面膜测试区、面膜+面膜仪测试区 | 面部，测试样品 D0/D14/D28 前后对比 | 统一为 `test_site`、`test_arm`、`group_name` |
| 测试环境 | 正常条件，部分章节写明评估方案 | 温度 21±1℃，相对湿度 50±5% | 流程中写明温度 21±1℃、湿度 50±10% RH、静坐 30min 等 | 温湿度影响皮肤测试结果，应结构化 |
| 测试仪器 | 仪器探头测量水分含量、TEWL | Corneometer 等皮肤水分测试设备 | MPA CTplus、VC-20、PRIMOS-CR、VISIA-CR 等 | 统一为 `instrument_name`、`instrument_model` |
| 结果呈现 | 概要结论 + 仪器评估 + 自我评估；有变化率和显著性 | 描述性统计表、变化值统计表、P 值、图、结论 | 每个指标一组：均值±标准差表、P 值表、柱状图、结果解释 | 统一为 `observation_fact` 长表 |
| 统计方法 | 描述性统计、正态分布检验、差异性分析等 | SW 正态性检验、配对 t 检验或 Wilcoxon | 配对样本 T 检验或 Wilcoxon 秩和检验，显著性星号 | 统一为 `statistical_method`、`p_value`、`significance_level` |
| 附录 | 有效人数、评估起止日期等 | 受试者信息、随机表、不良反应、样品照片 | 受试者信息表、参考文献、图片对比图 | 附录字段可作为审计和复核依据 |

### 1.3 共性字段、差异字段和同义字段

| 标准字段 | SGS 原始名称/表达 | CTI 原始名称/表达 | PONY 原始名称/表达 | 说明 |
|---|---|---|---|---|
| `report_no` | 报告编号 | 报告编号 | No. | 同义字段 |
| `issue_date` | 报告日期 | 报告日期 | 签发日期 | 同义字段 |
| `testing_agency` | 通标标准技术服务有限公司广州分公司 | 华测检测认证集团股份有限公司 | 谱尼测试集团 | 机构名称字段位置不同 |
| `sample_name` | 样品名称 | 样品名称 / Sample Name | 样品名称 / Sample Description | 中英混排，需要中英文别名 |
| `applicant_name` | 客户名称 / 委托单位 | 委托单位 / Applicant | 送检单位 / Applicant | 名称不同，语义相同 |
| `received_date` | 样品接收日期 | 样品接收信息不明显 | 到样日期 / Received Date | 部分报告缺失 |
| `test_period` | 样品评估时间 | 测试周期 | 测试日期 / Test Date | 可拆为开始/结束日期 |
| `study_objective` | 评估要求 / 目的 | 目的 | 试验目的 | 同义字段 |
| `reference_method` | 评估方法 / 协议方案 | 测试依据 | 试验依据和来源 / Reference Methods | 标准、指南、方案可能混写 |
| `subject_count` | 32 名受试者；附有效人数 | 33 人 | 30 例 | 需区分招募人数、完成数、有效人数 |
| `subject_profile` | 年龄 41-54 岁，亚洲成年敏感皮肤 | 女性，22-33 岁 | 女性，30-50 岁，皮肤干燥粗糙等 | 需保留人群限定 |
| `test_environment` | 正常条件 / 方案内说明 | 温度 21±1℃，RH 50±5% | 温度 21±1℃，RH 50±10% | 温湿度单位统一 |
| `indicator_raw_name` | 皮肤角质层水分含量；皮肤经表皮水分流失 TEWL 值 | 皮肤水分含量 | 经皮失水率 TEWL；皮肤颜色 ITA；面部紧致度 R0 | 指标对齐的核心 |
| `timepoint` | 使用样品 14 天后、28 天后 | 0h、0.5h、1h、2h | 基础值 D0、D14、D28 | 统一成 `D0/D14/D28` 或小时数 |
| `change_rate_pct` | 变化率，如 30.37%、-10.44% | 增长率，如 42.51% | 变化率，如 -21.10%、-32.99% | 增长/下降统一成有符号百分比 |
| `value_mean` | 部分概要页只给变化率，详细页给均值 | 均值 | 均值±标准差 | 若缺均值，保留空值并记录来源 |
| `value_sd` | 详细页中可能出现 | 标准差 | ± 后数值 | 从 `mean±sd` 拆分 |
| `p_value` | 显著性文字较多 | p 值 | P 值 | `0.000` 应保留原值，同时可标准化为 `<0.001` |
| `significance_level` | 有显著性差异 | p<0.050 或显著性描述 | `*`、`**`、`***`、`n.s.` | 统一为枚举和原始文本 |
| `effect_direction` | 水分升高好，TEWL 降低好 | 水分升高好 | TEWL/R0 降低好，R2/ITA 升高好 | 这是普通字段映射容易漏掉的关键 |

### 1.4 统一字段映射表

下面是我建议的第一版标准字段，既能覆盖题目样本，也方便后续扩展到几万份报告。

| 层级 | 标准字段 | 数据类型 | 原始别名示例 | 标准化规则 |
|---|---|---|---|---|
| report | `report_id` | string | 内部生成 | `agency + report_no` 或哈希生成 |
| report | `report_no` | string | 报告编号、No. | 去空格、保留大小写和后缀 |
| report | `issue_date` | date | 报告日期、签发日期 | 统一 ISO 日期 |
| report | `testing_agency` | string | SGS、华测、谱尼 | 标准机构名 + 原始机构名 |
| report | `source_file_hash` | string | 文件指纹 | SHA-256，用于去重和追溯 |
| sample | `sample_name` | string | 样品名称、Sample Name | 保留原文，必要时拆产品名/型号 |
| sample | `sample_batch_no` | string | 批号、编号、Lot No. | 空值统一为 null，不用 `—` |
| sample | `sample_specification` | string | 规格、数量和规格 | 原文保留，可再拆单位 |
| applicant | `applicant_name` | string | 委托单位、客户名称、Applicant | 机构名清洗，保留工商全称 |
| applicant | `applicant_address` | string | 客户地址、送检单位地址 | 地址标准化可后置 |
| study | `study_objective` | text | 目的、评估要求、试验目的 | 原文保留 + 功效枚举 |
| study | `claim_effects` | array | 保湿、修护、舒缓、紧致、抗皱 | 映射到功效词表 |
| study | `reference_method` | text | QB/T 4256、协议方案、参考文献 | 标准编号结构化 |
| study | `received_date` | date | 样品接收日期、到样日期 | 统一 ISO 日期 |
| study | `test_start_date` | date | 测试周期起始、评估时间 | 区间解析 |
| study | `test_end_date` | date | 测试周期结束、评估时间 | 区间解析 |
| subject | `subject_count_planned` | int | 30+3、招募人数 | 区分计划/完成/有效 |
| subject | `subject_count_valid` | int | 有效人数、使用样品人数 | 按时间点可变时放入 fact |
| subject | `sex` | enum | 女性、男/女 | 标准枚举 |
| subject | `age_min`/`age_max` | int | 22~33 岁、41 至 54 岁 | 区间拆分 |
| protocol | `test_site` | string | 面部、前臂内侧 | 标准部位词表 |
| protocol | `test_environment_temp_c` | number | 21±1℃ | 拆成中心值和容差 |
| protocol | `test_environment_rh_pct` | number | 50±5% RH | 拆成中心值和容差 |
| protocol | `instrument_name` | string | Corneometer、MPA CTplus、VISIA | 标准仪器词表 |
| fact | `indicator_code` | string | 内部标准码 | 指标本体主键，例如 `tewl` |
| fact | `indicator_raw_name` | string | 皮肤水分含量、经皮失水率 TEWL | 保留原始名称 |
| fact | `indicator_canonical_name` | string | 皮肤角质层水分含量、经表皮水分流失 TEWL | 同义词映射 |
| fact | `timepoint_code` | string | D0、D14、0.5h | 统一编码 |
| fact | `group_name` | string | 测试样品、空白对照区 | 统一组别 |
| fact | `value_mean` | number | 16.73±4.87 中的 16.73 | 数值拆分 |
| fact | `value_sd` | number | 16.73±4.87 中的 4.87 | 数值拆分 |
| fact | `unit_standard` | string | CU、g/(h·m²)、% | 单位标准化 |
| fact | `change_rate_pct` | number | 增长率、变化率 | 有符号百分比 |
| fact | `p_value` | number/string | 0.000、p<0.001 | 同时保留原值和标准值 |
| fact | `significance_level` | enum | n.s.、*、**、***、显著 | 标准枚举 |
| fact | `improvement_flag` | bool | 是否改善 | 根据指标方向计算，不直接相信文字 |
| trace | `source_page` | int | 页码 | 必填 |
| trace | `source_bbox` | array | PDF 坐标 | 支持人工复核 |
| trace | `source_text` | text | 原始单元格/段落 | 保留证据 |
| trace | `extraction_confidence` | number | OCR/模型置信度 | 低于阈值进入人工复核 |

### 1.5 指标本体示例

指标本体是这类项目的核心资产。字段名相同不代表含义相同，字段名不同也不代表含义不同。

| 标准指标码 | 标准名称 | 同义词/机构表达 | 单位/形态 | 改善方向 | 说明 |
|---|---|---|---|---|---|
| `skin_moisture_content` | 皮肤角质层水分含量 | 皮肤水分含量、水分含量、Corneometer Unit | 仪器指数或 CU | 越高越好 | CTI 的“皮肤水分含量”和 SGS 的“皮肤角质层水分含量”可对齐 |
| `tewl` | 经表皮水分流失 TEWL | 皮肤经表皮水分流失 TEWL 值、经皮失水率 TEWL | g/(h·m²) 或仪器指数 | 越低越好 | SGS 与 PONY 的 TEWL 表达不同，但含义一致 |
| `skin_firmness_r0` | 面部紧致度 R0 | 面部紧致度 R0、紧致度 | 仪器指数 | 通常越低越好 | R0 越低表示皮肤越紧致，不能简单按“上升=改善”判断 |
| `skin_elasticity_r2` | 面部皮肤弹性 R2 | 面部皮肤弹性 R2、弹性 R2 | 仪器指数 | 越高越好 | 与 R0 方向相反 |
| `skin_color_ita` | 皮肤颜色 ITA° | ITA、皮肤颜色 ITA | 度 | 越高通常表示肤色更明亮 | 需结合功效宣称解释 |

---

## 2. 数据标准化方案

### 2.1 整体流程

```mermaid
flowchart TD
    A["原始报告 PDF / 图片"] --> B["文件接入：哈希、来源、机构、批次登记"]
    B --> C["文档类型识别：文本 PDF / 扫描 PDF / 图片 / 混合版式"]
    C --> D1["文本型 PDF：PyMuPDF / pdfplumber 抽文本和表格"]
    C --> D2["扫描型 PDF：渲染图片 + OCR + 版面分析"]
    D1 --> E["章节切分：封面、样品信息、方法、结果、附录"]
    D2 --> E
    E --> F["实体抽取：报告、样品、委托方、受试者、环境、仪器"]
    F --> G["结果表识别：指标、组别、时间点、均值、SD、变化率、P 值"]
    G --> H["指标本体映射：同义词、单位、改善方向、统计口径"]
    H --> I["数值标准化：日期、单位、百分比、P 值、D0/D14/D28"]
    I --> J["质量校验：Schema、公式复算、逻辑规则、置信度"]
    J --> K{"是否通过阈值？"}
    K -->|通过| L["标准化数据入库：report / sample / study / observation_fact"]
    K -->|低置信度| M["人工复核工作台：显示原文页码和框选区域"]
    M --> L
    L --> N["交付：Markdown/Excel/API/Parquet/知识库"]
```

流程说明：

1. **接入层**：保存原始文件，不覆盖、不改名，以 SHA-256 去重；记录来源 URL、下载时间、任务批次。
2. **版式识别层**：判断是否可直接抽文本。SGS、CTI 可走文本型 PDF；PONY 这种扫描件必须走 OCR 和表格结构识别。
3. **章节定位层**：先粗分章节，再抽字段。这样比全文正则更稳定，例如“报告编号”在封面、页眉、正文中会重复出现。
4. **字段抽取层**：封面字段用规则和模板；正文段落用规则 + 小模型；表格用结构化表格抽取。
5. **指标标准化层**：通过指标本体把不同名称归一，并引入“改善方向”。例如 TEWL 降低是改善，皮肤水分含量升高是改善。
6. **质量校验层**：数值不能只抽出来，还要能复算。比如 `变化率 = (D14 - D0) / D0 * 100%`，结果应与报告中的变化率接近。
7. **人工复核层**：低置信度或高价值字段进入人工复核。人工修正结果反哺模板和指标词库。
8. **交付层**：对业务方输出宽表，对工程系统保留长表和证据链。

### 2.2 推荐数据模型：长表优先，宽表后置

很多人会直接设计成：

| 报告编号 | 样品名 | 水分 D0 | 水分 D14 | 水分 D28 | TEWL D0 | TEWL D14 | TEWL D28 |
|---|---|---|---|---|---|---|---|

这种宽表短期看起来方便，但一旦新增机构、组别、时间点、指标、统计方法，就会疯狂加列。我的建议是先建长表：

| report_id | sample_name | indicator_code | raw_indicator_name | group_name | timepoint | value_mean | value_sd | change_rate_pct | p_value | improvement_flag | source_page |
|---|---|---|---|---|---|---:|---:|---:|---:|---|---:|
| SGS_GZCPCH25001949 | 皙之密 焕活安瓶液 | skin_moisture_content | 皮肤角质层水分含量 | 测试样品 | D14 | null | null | 30.37 | null | true | 4 |
| SGS_GZCPCH25001949 | 皙之密 焕活安瓶液 | tewl | 皮肤经表皮水分流失TEWL值 | 测试样品 | D28 | null | null | -10.44 | null | true | 4 |
| CTI_A2190104206101001C | Beauté の Hee 面膜仪 | skin_moisture_content | 皮肤水分含量 | 面膜+面膜仪测试区 | 0.5h | 35.55 | 8.33 | 42.51 | 0.014 | true | 10 |
| PONY_MSEPCHUG6541947R7 | 高透活肌技术热水器 | tewl | 经皮失水率TEWL | 测试样品 | D28 | 11.21 | 2.98 | -32.99 | 0.000 | true | 21 |

长表好处：

- 一个指标一行，天然支持新增指标；
- 同一报告可有多个组别、多个时间点；
- 可追溯到页码、表格、单元格；
- 业务需要宽表时，用 SQL/Pandas pivot 即可生成。

### 2.3 关键难点与解决思路

#### 难点 1：扫描件和复杂表格识别

PONY 样本是扫描型 PDF，普通文本抽取结果为空。它的结果页又是“表格 + 图 + 结果解释”的混合版式，容易出现以下问题：

- OCR 把 `D14`、`D28`、`P 值`、`***` 识别错；
- 表格线较浅，单元格合并，列标题跨行；
- 页眉、页脚、盖章、二维码会干扰正文识别；
- 图表中的数值不应优先作为结构化值，表格才是主证据。

解决思路：

1. 先判断 PDF 是否有文本层；没有文本层则按页渲染为图片。
2. 使用版面分析识别标题、正文、表格、图、页眉、页脚。
3. 对表格区域单独做 OCR，避免整页 OCR 打乱顺序。
4. 表格解析后做“表头语义校验”：必须能识别出指标名、时间点、均值/SD、变化率、P 值等核心列。
5. 每个数值保存 `source_page + bbox + source_text + confidence`，方便人工复核。

#### 难点 2：指标名称对齐不是简单相似度匹配

典型例子：

- SGS：`皮肤经表皮水分流失TEWL值`
- PONY：`经皮失水率TEWL`

二者是同一类 TEWL 指标，但名称不同。相反，`皮肤水分含量` 和 `皮肤经表皮水分流失TEWL值` 都含“皮肤/水分”，如果只靠字符串相似度，可能误把 TEWL 归到水分含量。

解决思路：

1. 建立指标本体：每个标准指标有标准名、同义词、单位、改善方向、强特征词。
2. 强特征优先：`TEWL`、`ITA`、`R0`、`R2` 等缩写优先锁定指标。
3. 再做别名匹配、模糊匹配、上下文匹配。
4. 对高风险指标设置人工确认，例如 R0/R2、TEWL、水分含量、红斑、黑色素、ITA。
5. 指标本体要版本化：`indicator_ontology_version` 写入结果表，保证历史数据可解释。

#### 难点 3：单位、时间点和改善方向标准化

报告中常见表达：

- 时间点：`使用样品14天后`、`14天后(D14)`、`0.5h`、`1h`、`2h`；
- 变化：`增长率`、`变化率`、`下降率`；
- 显著性：`有显著性差异`、`p<0.050`、`***`、`n.s.`；
- 方向：水分升高是好，TEWL 降低是好，R0 降低通常是紧致改善，R2 升高是弹性改善。

解决思路：

1. 时间点统一成 `timepoint_code` 和 `timepoint_order`，例如 `D14 -> 14`，`0.5h -> 0.0208` 天。
2. 百分比统一成有符号数值，例如 `-21.10% -> -21.10`。
3. P 值保留原文和标准值，`0.000` 可标准化为 `<0.001`，但原始输出仍保存。
4. 用 `effect_direction` 计算 `improvement_flag`，不直接相信“改善/显著”这样的自然语言描述。

### 2.4 验收标准：如何证明标准化数据是正确的

我会从四层验收。

#### 1）字段级准确率

建立 30-50 份人工标注 Gold Set，覆盖 SGS、CTI、PONY、扫描件、表格、段落等类型。

| 字段类型 | 验收指标 | 目标 |
|---|---|---|
| 报告编号、日期、样品名、机构名 | 精确匹配率 | ≥ 98% |
| 样品/委托方/测试周期 | 字段级 F1 | ≥ 95% |
| 指标名称映射 | Top-1 准确率 | ≥ 95%，高风险指标人工复核 |
| 数值字段 | 数值误差 | 绝对误差 ≤ 0.01 或与原文一致 |
| 表格行完整性 | 行召回率 | ≥ 95% |
| 扫描 OCR 关键字段 | 人工复核后准确率 | ≥ 98% |

#### 2）公式级校验

对能复算的字段做自动校验：

- `change_rate_pct ≈ (post_value - baseline_value) / baseline_value * 100`
- `delta ≈ post_value - baseline_value`
- `p_value < 0.05` 应对应显著性标记；
- TEWL/R0 降低时 `improvement_flag = true`；
- 水分含量/R2/ITA 升高时 `improvement_flag = true`。

#### 3）证据级校验

每个关键字段都能回到原文：

- 页码；
- 表格/段落类型；
- bbox 坐标；
- 原始文本；
- 抽取工具和版本；
- 抽取置信度。

如果业务方质疑某个值，可以直接打开对应页和框选区域，而不是在代码里反查。

#### 4）批量稳定性校验

上线后做监控：

- 每批报告字段缺失率；
- 每家机构模板漂移率；
- OCR 平均置信度；
- 人工复核通过率；
- 指标未映射率；
- 单位异常率；
- 结果表行数异常。

一旦某家机构换模板，系统应能从指标中发现：比如报告编号抽取正常，但结果表行召回突然下降。

---

## 3. 工程落地

### 3.1 技术栈选择

| 模块 | 技术选择 | 原因 |
|---|---|---|
| 语言 | Python | PDF/OCR/NLP/数据处理生态最完整，适合快速迭代 |
| PDF 文本抽取 | PyMuPDF、pdfplumber | PyMuPDF 快，适合页级文本和坐标；pdfplumber 适合表格和字符坐标 |
| 扫描件 OCR | PaddleOCR/PP-Structure、docTR、Surya 等可替换 OCR 组件 | 中文 OCR 和表格版面识别能力较好；生产中应可插拔 |
| 表格识别 | 文本型 PDF 用 pdfplumber/Camelot；扫描件用版面检测 + OCR 表格重建 | 两类 PDF 处理路径不同 |
| 字段抽取 | 规则模板 + 小模型/LLM 结构化输出 | 封面字段适合规则，复杂段落适合模型辅助 |
| 指标对齐 | 指标本体词库 + 强特征规则 + 向量相似度 + 人工确认 | 避免纯 LLM/纯相似度误判 |
| 数据校验 | Pydantic、Pandera、Great Expectations | Schema、数值范围、公式校验 |
| 存储 | 原始文件放对象存储；结构化结果放 PostgreSQL；分析交付放 Parquet/DuckDB | 兼顾追溯、查询和批量分析 |
| 任务编排 | Prefect/Airflow + Celery/RQ | 批量异步处理，支持失败重试 |
| API | FastAPI | 便于提供上传、查询、导出服务 |
| 人工复核 | Streamlit 或轻量 React 页面 | 显示原图、bbox、抽取值、候选标准字段 |

### 3.2 核心函数：从多份报告中提取同一指标并统一输出

我在同目录提供了一个可运行原型：

```bash
python .\prototype_extract_indicator.py --indicator tewl --format markdown
python .\prototype_extract_indicator.py --indicator skin_moisture_content --format markdown
```

原型代码位置：`prototype_extract_indicator.py`

它模拟了抽取层已经得到的半结构化行，然后完成：

1. 原始指标名标准化；
2. 同义字段映射；
3. `mean±sd` 拆分；
4. 百分比、P 值解析；
5. 根据指标方向判断是否改善；
6. 输出统一长表。

核心思想如下：

```python
def extract_same_indicator(rows, target_indicator):
    target_code, _ = canonicalize_indicator(target_indicator)
    normalized = normalize_rows(rows)
    matched = [r for r in normalized if r.canonical_indicator_code == target_code]
    return sorted(matched, key=lambda r: (r.report_id, r.group, r.timepoint_order))
```

更关键的是 `canonicalize_indicator` 的策略：先用 `TEWL/ITA/R0/R2` 等强特征锁定指标，再做普通同义词和模糊匹配。这样可以避免把“皮肤经表皮水分流失 TEWL 值”误归为“皮肤水分含量”。

示例输出 1：统一 TEWL 指标。

| agency | sample | indicator | raw_name | time | group | n | value±sd | change% | improved | p | page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| PONY 谱尼 | 高透活肌技术热水器 | 经表皮水分流失 TEWL | 经皮失水率TEWL | D0 | 测试样品 | 30 | 16.73±4.87 |  |  |  | 21 |
| PONY 谱尼 | 高透活肌技术热水器 | 经表皮水分流失 TEWL | 经皮失水率TEWL | D14 | 测试样品 | 30 | 13.2±3.2 | -21.1 | True | 0 | 21 |
| PONY 谱尼 | 高透活肌技术热水器 | 经表皮水分流失 TEWL | 经皮失水率TEWL | D28 | 测试样品 | 30 | 11.21±2.98 | -32.99 | True | 0 | 21 |
| SGS | 皙之密 焕活安瓶液 | 经表皮水分流失 TEWL | 皮肤经表皮水分流失TEWL值 | D14 | 测试样品 | 29 |  | -5.62 | True |  | 4 |
| SGS | 皙之密 焕活安瓶液 | 经表皮水分流失 TEWL | 皮肤经表皮水分流失TEWL值 | D28 | 测试样品 | 30 |  | -10.44 | True |  | 4 |

示例输出 2：统一皮肤水分含量指标。

| agency | sample | indicator | raw_name | time | group | n | value±sd | change% | improved | p | page |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CTI 华测 | Beauté の Hee 面膜仪 | 皮肤角质层水分含量 | 皮肤水分含量 | 0h | 面膜+面膜仪测试区 | 33 | 24.94±4.62 |  |  |  | 10 |
| CTI 华测 | Beauté の Hee 面膜仪 | 皮肤角质层水分含量 | 皮肤水分含量 | 0.5h | 面膜+面膜仪测试区 | 33 | 35.55±8.33 | 42.51 | True | 0.014 | 10 |
| CTI 华测 | Beauté の Hee 面膜仪 | 皮肤角质层水分含量 | 皮肤水分含量 | 1h | 面膜+面膜仪测试区 | 33 | 33.28±8 | 33.42 | True | 0 | 10 |
| CTI 华测 | Beauté の Hee 面膜仪 | 皮肤角质层水分含量 | 皮肤水分含量 | 2h | 面膜+面膜仪测试区 | 33 | 31.52±6.85 | 26.38 | True | 0 | 10 |
| SGS | 皙之密 焕活安瓶液 | 皮肤角质层水分含量 | 皮肤角质层水分含量 | D14 | 测试样品 | 32 |  | 30.37 | True |  | 4 |
| SGS | 皙之密 焕活安瓶液 | 皮肤角质层水分含量 | 皮肤角质层水分含量 | D28 | 测试样品 | 32 |  | 42.59 | True |  | 4 |

### 3.3 从几百份扩展到几万份时的调整

如果只有几百份，可以人工下载、半自动抽取、人工复核。到几万份时，需要从“脚本”升级为“数据生产系统”。

#### 1）架构升级

- 原始文件进入对象存储，按 `agency/year/batch/hash` 分区；
- 任务队列异步处理，每页 OCR 可并行；
- 文本 PDF 和扫描 PDF 分开处理，避免所有文件都走昂贵 OCR；
- 抽取结果分层存储：raw extraction、normalized facts、curated facts；
- 所有处理步骤记录版本：OCR 模型版本、模板版本、指标本体版本、代码版本。

#### 2）模板和模型迭代

- 每家机构建立模板指纹：页眉、报告编号格式、目录关键词、结果表结构；
- 模板命中时走高精度规则；
- 模板未知时走通用版面模型 + LLM 辅助；
- 未映射指标进入待审核池，审核后写回指标本体；
- 人工复核数据可用于训练章节分类、表格识别和字段抽取模型。

#### 3）质量和成本控制

- OCR 是成本大头，应先判断文本层，能不 OCR 就不 OCR；
- 对低价值页跳过图表 OCR，例如声明页、页脚热线、二维码；
- 对关键字段设置更高质量阈值：报告编号、样品名、指标值、P 值；
- 批量处理后自动生成 QA 报告；
- 高置信度结果抽样复核，低置信度结果全量复核。

#### 4）数据服务化

最终数据不只是交 Excel，而应提供：

- 按样品查询所有功效证据；
- 按指标查询跨机构结果；
- 按功效宣称生成证据摘要；
- 导出监管/客户需要的 Markdown、Excel、JSON；
- 支持溯源：点击任一标准化字段，打开原报告页和框选区域。

---

## 4. 我认为这个方案的差异化点

1. **不是只讲 OCR，而是讲数据资产**：把报告转成 `report/sample/study/observation_fact/trace`，后续能持续复用。
2. **长表建模优先**：能自然支持多机构、多指标、多时间点、多组别。
3. **指标本体包含“改善方向”**：TEWL、R0 这类指标不能简单按数值升高判断。
4. **证据链完整**：每个值都能回到原始页码和 bbox，这对检测报告类数据尤其重要。
5. **质量验收可量化**：字段准确率、公式复算、OCR 置信度、模板漂移都有明确指标。
6. **工程扩展路径清晰**：从百份半自动到万份批处理，架构上有队列、版本、监控、人工复核闭环。

---

## 5. 附：样本来源和原型

本次分析使用的公开样本来源见文末参考链接。若在本地复现实验，可将 3 份 PDF 下载到调研目录：

- `sgs_assessment_2025.pdf`
- `cti_moisture_test.pdf`
- `pony_moisture_report.pdf`
- `prototype_extract_indicator.py`

GitHub 仓库中不直接再分发第三方 PDF/截图，仅保留样本来源链接、答案和可运行原型。

可运行命令：

```bash
cd D:\1codex\liangchao_cosmetic_standardization
python .\prototype_extract_indicator.py --indicator tewl --format markdown
python .\prototype_extract_indicator.py --indicator skin_moisture_content --format markdown
```

---

## 6. 参考链接

- SGS 样本报告：[GZCPCH25001949-01_CN PDF](https://bwlchina.com/Upload/Template/yizhu/Files/202509/dfc07da5-28a6-445c-9492-89808f1422c4.pdf)
- CTI 华测样本报告：[A2190104206101001C PDF](https://www.facehelper.jp/img/data_ch.pdf)
- PONY 谱尼样本报告：[MSEPCHUG6541947R7 PDF](https://report.ponytest.com/doc/MSEPCHUG6541947R7.pdf)
- 国家药监局：《[化妆品功效宣称评价规范](https://www.nmpa.gov.cn/xxgk/fgwj/xzhgfxwj/20210409160321110.html)》
