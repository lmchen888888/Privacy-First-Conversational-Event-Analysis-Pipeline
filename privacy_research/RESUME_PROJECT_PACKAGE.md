# 中英文简历项目包

> 全包统一口径：**AI-assisted preliminary coding（AI 辅助初步编码）**。没有人工双人编码、人工一致性指标或独立验证。

## 一、项目标题

中文：**隐私优先的会话事件分析流水线｜AI 辅助初步编码**

English: **Privacy-First Conversational Event Analysis Pipeline | AI-Assisted Preliminary Coding**

## 二、中文简历 Bullet

- 构建本地可复跑的会话 NLP 流水线，校验 52,560 条结构化记录，以四字段完全相等规则去除 300 条重复记录，并用固定种子完成事件片段化与分层抽样。
- 设计 A/B 匿名、季度日期桶与最小字段输出；原文只读且不离开本机，自动隐私扫描未发现结构化标识符、源发送者或长原文精确匹配。
- 依据预定义手册完成 80 个候选事件的 **AI 辅助初步编码**：保留 31 个可观察压力事件、排除 49 个误报，并将 3 个语义不足回应标为 `uncertain_insufficient_context`。
- 生成回应类型 × 30/60 分钟短期结果的探索性计数、类型内比例与 Wilson 95% 区间，并通过完整性门禁、数据指纹和单元测试防止缺失结果或错样本标签被静默发布。

## 三、English Resume Bullets

- Built a reproducible, local-only NLP pipeline for 52,560 structured chat records, removing 300 exact duplicates and applying deterministic sessionisation and stratified sampling.
- Implemented A/B pseudonymisation, quarter-level date bucketing, data-minimised outputs, and privacy scans that found no persisted structured identifiers, source senders, or long source-text matches.
- Applied a predefined protocol as **AI-assisted preliminary coding** to 80 candidates, retaining 31 observable stress events, excluding 49 false positives, and marking three ambiguous responses as `uncertain_insufficient_context`.
- Produced exploratory 30/60-minute association tables with counts, within-response proportions, Wilson 95% intervals, completeness gates, dataset-fingerprint safeguards, and automated tests.

## 四、English Portfolio Case Study（约 200 词）

I built a privacy-first, local-only pipeline to explore how observable responses co-occurred with short-term conversational outcomes after academic or future-pressure expressions. The source contained 52,560 structured messages. I validated the schema, removed 300 exact duplicates using timestamp, sender, message type, and content, collapsed nearby keyword hits into episodes, and drew a deterministic stratified sample of 80 candidates.

Privacy shaped the architecture. Raw text remained read-only and local; persisted event data contained only an anonymous event ID, participant A/B, a quarter-level date bucket, categorical labels, and coding provenance. An automated scan found no structured identifiers, source-sender values, or exact source-text matches of 12 or more characters in outputs.

Using a predefined protocol, I completed **AI-assisted preliminary coding**, not human annotation or independent validation. Of 80 candidates, 31 were retained as observable stress events and 49 were excluded as forwarded content, generated text, jokes, neutral plans, third-party pressure, or insufficient evidence. Three retained responses were explicitly marked `uncertain_insufficient_context`.

The pipeline generated exploratory response-by-outcome tables for 30- and 60-minute windows with counts, within-response proportions, and Wilson intervals. Small per-type denominators (3–9), nested events, selection effects, and definitional overlap between “no timely response” and 30-minute “exit” prevent causal, predictive, or generalisable claims. The defensible outcome is a reproducible, privacy-minimised research workflow and a transparent preliminary evidence trail.

## 五、技术栈

- Python 3 标准库：`csv`、`datetime`、`re`、`hashlib`、`random`、`zipfile`、`statistics/math`
- 数据处理：确定性完全去重、关键词召回、会话片段化、分层随机抽样
- 统计：列联计数、类型内比例、Wilson 95% 区间、30/60/90 分钟片段阈值敏感性分析
- 质量与隐私：`unittest`、完整性门禁、整体数据指纹、A/B 化、季度桶、输出隐私扫描
- 编码方法：预定义手册下的 **AI-assisted preliminary coding**

## 六、方法、结果与局限

方法：先用规则高召回候选，再按“是否为本人压力 → 触发类型 → 第一条实质回应 → 30/60 分钟结果”的固定顺序进行 AI 辅助初步编码。混合回应按首个可编码分句归类；证据不足时使用 `uncertain_insufficient_context`。

结果：52,560 条输入中有 52,260 条完全去重后的记录；144 个关键词命中合并为 132 个主阈值事件，分层抽取 80 个候选。初步语义复核保留 31 个（27 个学业压力、3 个职业/未来压力、1 个一般未来不确定），排除 49 个。建议回应的 7/7 和追问回应的 4/4 在 30/60 分钟窗口与“继续/修复”共现；但对应 Wilson 下界分别只有 64.6% 和 51.0%，分母很小。无及时回应的 5/5 在 30 分钟被编码为退出，但这部分来自操作定义重合；到 60 分钟有 1/5 出现后续继续/修复。

局限：单一双人对话、事件嵌套、分层样本未加权、关键词漏检与误报、语气/媒体信息缺失、窗口外沟通不可见。当前只有 AI 辅助初步编码，没有人工双人编码、人工一致性或独立验证；结果只能描述样本内共现，不能用于因果解释、预测、人格诊断或关系判断。

## 七、可辩护的面试讲述

“这个项目最重要的不是得到一个漂亮结论，而是把隐私、可复现性和研究诚信变成了流水线约束。我先把 5.2 万条记录保持只读，在本机完成完全去重和高召回候选检索，再把持久化事件压缩到 A/B、季度和类别字段。一个关键发现是规则召回的 80 个候选里有 49 个并不是真实的本人压力表达，常见来源是转发内容、生成文本、玩笑或中性计划。这让我把关键词规则定位为候选生成器，而不是分类模型。随后我依据固定手册做 AI-assisted preliminary coding，并把模糊回应明确记为 uncertain，而不是猜测。统计层只输出计数、类型内比例和 Wilson 区间；我还特别标注了‘无及时回应’与 30 分钟‘退出’存在定义重合。为了防止误用，我加入完整性门禁、整体数据指纹和隐私扫描。这个项目能证明的是我会设计一个可审计的数据研究流程，不能证明某种回应会导致更好的关系结果。”

面试追问时可进一步解释：

- 为什么采用四字段完全去重，以及它如何避免把不同时间的真实重复话语误删。
- 为什么分层抽样增加覆盖，却不能直接估计原始聊天中的自然发生率。
- 为什么小样本比例使用 Wilson 区间，以及为什么区间仍未解决事件依赖与代表性问题。
- 为什么 49/80 的排除率暴露了关键词规则的高误报，而不是“模型准确率”。
- 为什么数据指纹门禁能阻止事件号在输入、种子或样本规模变化后静默错配。
