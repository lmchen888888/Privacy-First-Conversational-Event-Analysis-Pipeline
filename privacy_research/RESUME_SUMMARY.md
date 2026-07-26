# 简历项目摘要

> 证据等级：**AI-assisted preliminary coding（AI 辅助初步编码）**。未进行人工双人编码、人工一致性评估或独立验证。

## 中文标题

**隐私优先的会话事件分析流水线｜AI 辅助初步编码**

- 构建本地可复跑的会话 NLP 流水线，校验 52,560 条结构化记录，以四字段完全相等规则去除 300 条重复记录，并用固定种子完成事件片段化与分层抽样。
- 设计 A/B 匿名、季度日期桶与最小字段输出；原文只读且不离开本机，自动隐私扫描未发现结构化标识符、源发送者或长原文精确匹配。
- 依据预定义手册完成 80 个候选事件的 **AI 辅助初步编码**：保留 31 个可观察压力事件、排除 49 个误报，并将 3 个语义不足回应标为 `uncertain_insufficient_context`。
- 生成回应类型 × 30/60 分钟短期结果的探索性计数、类型内比例与 Wilson 95% 区间，并通过完整性门禁、数据指纹和单元测试防止缺失结果或错样本标签被静默发布。

## English title

**Privacy-First Conversational Event Analysis Pipeline | AI-Assisted Preliminary Coding**

- Built a reproducible, local-only NLP pipeline for 52,560 structured chat records, removing 300 exact duplicates and applying deterministic sessionisation and stratified sampling.
- Implemented A/B pseudonymisation, quarter-level date bucketing, data-minimised outputs, and privacy scans that found no persisted structured identifiers, source senders, or long source-text matches.
- Applied a predefined protocol as **AI-assisted preliminary coding** to 80 candidates, retaining 31 observable stress events, excluding 49 false positives, and explicitly marking three ambiguous responses as `uncertain_insufficient_context`.
- Produced exploratory 30/60-minute association tables with counts, within-response proportions, Wilson 95% intervals, completeness gates, dataset-fingerprint safeguards, and automated tests.

## 使用边界

简历中可陈述工程方法、匿名化设计、候选处置与探索性表格；不得写成“人工标注”“双人编码”“高一致性”“独立验证”“预测准确率”或因果结论。面试时不要展示任何原文、姓名、账号、精确日期、截图或可识别细节。
