# 回应方式与短期结果

本报告仅描述同一会话内的共现关系，不作因果解释。
编码来源：**AI-assisted preliminary coding**；未经人工双人编码或独立验证。

## 样本处置

关键词规则召回 80 个抽样候选；AI 辅助初步编码保留 31 个、排除 49 个。

保留事件包括 academic_pressure=27、career_future_pressure=3、general_future_uncertainty=1。

## 30m 窗口

| 回应类型 | 结果 | 计数 | 类型内比例 | Wilson 95%区间 |
|---|---|---:|---:|---:|
| validation | continue_or_repair | 2 | 66.7% | [20.8%, 93.9%] |
| validation | escalation | 0 | 0.0% | [0.0%, 56.1%] |
| validation | exit | 1 | 33.3% | [6.1%, 79.2%] |
| validation | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 56.1%] |
| follow_up | continue_or_repair | 4 | 100.0% | [51.0%, 100.0%] |
| follow_up | escalation | 0 | 0.0% | [0.0%, 49.0%] |
| follow_up | exit | 0 | 0.0% | [0.0%, 49.0%] |
| follow_up | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 49.0%] |
| advice | continue_or_repair | 7 | 100.0% | [64.6%, 100.0%] |
| advice | escalation | 0 | 0.0% | [0.0%, 35.4%] |
| advice | exit | 0 | 0.0% | [0.0%, 35.4%] |
| advice | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 35.4%] |
| shift | continue_or_repair | 7 | 77.8% | [45.3%, 93.7%] |
| shift | escalation | 1 | 11.1% | [2.0%, 43.5%] |
| shift | exit | 1 | 11.1% | [2.0%, 43.5%] |
| shift | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 29.9%] |
| no_timely_response | continue_or_repair | 0 | 0.0% | [0.0%, 43.4%] |
| no_timely_response | escalation | 0 | 0.0% | [0.0%, 43.4%] |
| no_timely_response | exit | 5 | 100.0% | [56.6%, 100.0%] |
| no_timely_response | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 43.4%] |
| uncertain_insufficient_context | continue_or_repair | 2 | 66.7% | [20.8%, 93.9%] |
| uncertain_insufficient_context | escalation | 0 | 0.0% | [0.0%, 56.1%] |
| uncertain_insufficient_context | exit | 1 | 33.3% | [6.1%, 79.2%] |
| uncertain_insufficient_context | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 56.1%] |

## 60m 窗口

| 回应类型 | 结果 | 计数 | 类型内比例 | Wilson 95%区间 |
|---|---|---:|---:|---:|
| validation | continue_or_repair | 2 | 66.7% | [20.8%, 93.9%] |
| validation | escalation | 0 | 0.0% | [0.0%, 56.1%] |
| validation | exit | 1 | 33.3% | [6.1%, 79.2%] |
| validation | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 56.1%] |
| follow_up | continue_or_repair | 4 | 100.0% | [51.0%, 100.0%] |
| follow_up | escalation | 0 | 0.0% | [0.0%, 49.0%] |
| follow_up | exit | 0 | 0.0% | [0.0%, 49.0%] |
| follow_up | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 49.0%] |
| advice | continue_or_repair | 7 | 100.0% | [64.6%, 100.0%] |
| advice | escalation | 0 | 0.0% | [0.0%, 35.4%] |
| advice | exit | 0 | 0.0% | [0.0%, 35.4%] |
| advice | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 35.4%] |
| shift | continue_or_repair | 6 | 66.7% | [35.4%, 87.9%] |
| shift | escalation | 1 | 11.1% | [2.0%, 43.5%] |
| shift | exit | 2 | 22.2% | [6.3%, 54.7%] |
| shift | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 29.9%] |
| no_timely_response | continue_or_repair | 1 | 20.0% | [3.6%, 62.4%] |
| no_timely_response | escalation | 0 | 0.0% | [0.0%, 43.4%] |
| no_timely_response | exit | 4 | 80.0% | [37.6%, 96.4%] |
| no_timely_response | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 43.4%] |
| uncertain_insufficient_context | continue_or_repair | 2 | 66.7% | [20.8%, 93.9%] |
| uncertain_insufficient_context | escalation | 0 | 0.0% | [0.0%, 56.1%] |
| uncertain_insufficient_context | exit | 1 | 33.3% | [6.1%, 79.2%] |
| uncertain_insufficient_context | uncertain_insufficient_context | 0 | 0.0% | [0.0%, 56.1%] |

## 描述性读法

在当前 31 个保留事件中，建议回应后 30 分钟内出现继续/修复 7/7，追问回应为 4/4。转移回应为 7/9（30 分钟）和 6/9（60 分钟）。

无及时回应的 5 个事件在 30 分钟窗口全部编码为退出；这一结果部分来自类别定义本身，不能视为独立发现。到 60 分钟时，其中 1 个出现后续继续/修复。

各回应类型分母仅为 3–9 个，Wilson 区间很宽；这些模式只用于探索性描述与后续人工复核优先级，不能排序回应优劣或作预测。
