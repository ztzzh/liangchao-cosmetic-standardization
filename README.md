# 化妆品功效检测报告数据标准化方案

这是量潮科技数据工程师笔试题的 Markdown 作答与一个轻量可运行原型。

## 内容

- `answer.md`：完整笔试答案，覆盖模式识别、字段映射、标准化流程、工程落地和规模化方案。
- `prototype_extract_indicator.py`：核心原型，演示如何从多机构报告抽取同一指标并统一输出为长表。
- `SAMPLE_SOURCES.md`：公开样本报告来源说明。

## 原型运行

无需安装第三方依赖，直接运行：

```bash
python prototype_extract_indicator.py --indicator tewl --format markdown
python prototype_extract_indicator.py --indicator skin_moisture_content --format markdown
```

示例能力：

- 将 SGS 的“皮肤经表皮水分流失TEWL值”和 PONY 的“经皮失水率TEWL”统一为 `tewl`。
- 将 CTI 的“皮肤水分含量”和 SGS 的“皮肤角质层水分含量”统一为 `skin_moisture_content`。
- 根据指标改善方向判断结果是否改善，例如 TEWL 越低越好，皮肤水分含量越高越好。

## 设计重点

本方案不是一次性的 PDF 抽字段脚本，而是面向长期数据资产建设：

- 统一数据模型：`report / sample / study_protocol / observation_fact / extraction_trace`
- 指标本体：同义词、单位、时间点、改善方向、统计口径
- 证据追溯：页码、原文、bbox、抽取置信度
- 质量验收：字段准确率、公式复算、逻辑校验、人工复核闭环
- 规模化：文本 PDF 与扫描 PDF 分流、模板版本化、任务队列、监控告警

## 说明

公开 PDF 样本体积较大且属于第三方报告，本仓库不直接再分发原始 PDF/截图；所有样本来源链接见 `SAMPLE_SOURCES.md` 和 `answer.md` 末尾参考链接。
