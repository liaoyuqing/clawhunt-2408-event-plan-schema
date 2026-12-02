# 字段说明表 · event_plan.v1.json

Schema 文件：`schemas/ops/event_plan.v1.json`，遵循 JSON Schema draft 2020-12。
顶层对象 `additionalProperties: false`，下列 11 个字段必填，另有一个可选字段 `lint_issues`。
"字数"一律按 Unicode 字符（码点）计，由 `maxLength` 表达。

| 字段 | 类型 | 约束 | 取值 / 说明 |
| --- | --- | --- | --- |
| title | string | 必填，minLength 1，maxLength 40 | 活动标题，最多 40 字 |
| one_liner | string | 必填，minLength 1，maxLength 60 | 一句话简介，最多 60 字 |
| goal | string | 必填，minLength 1 | 活动目标描述 |
| kpis | array | 必填，minItems 1 | 每项对象见下 |
| kpis[].name | string | 必填，枚举 | 报名人数 / 到场率 / 新增对接意向数 / 满意度 |
| kpis[].target_value | integer | 必填，整数 | 目标值，必须为整数（不接受小数） |
| agenda | array | 必填，minItems 3，maxItems 20 | 议程 3–20 项 |
| agenda[].start | string | 必填，正则 `^([01][0-9]\|2[0-3]):[0-5][0-9]$` | 开始时刻 HH:MM（24 小时制） |
| agenda[].end | string | 必填，同上正则 | 结束时刻 HH:MM |
| agenda[].segment | string | 必填，minLength 1 | 环节名称 |
| agenda[].purpose | string | 必填，minLength 1 | 环节目的 |
| agenda[].format | string | 必填，枚举 | 开场 / 分享 / 圆桌 / 互动 / 对接 / 茶歇 / 合影 |
| agenda[].owner_role | string | 必填，minLength 1 | 该环节负责角色 |
| roles | array | 必填，minItems 1 | 分工列表 |
| roles[].role | string | 必填，minLength 1 | 角色名称 |
| roles[].tasks | array | 必填，minItems 1，项为 string | 该角色任务清单 |
| roles[].due | string | 必填，正则 `^T[+-][0-9]+$` | 相对活动日的截止标记，如 T-7、T+1 |
| materials | array | 必填 | 物料列表 |
| materials[].name | string | 必填，minLength 1 | 物料名称 |
| materials[].quantity | integer | 必填，minimum 0 | 数量，非负整数 |
| materials[].owner_role | string | 必填，minLength 1 | 物料负责角色 |
| materials[] （整项） | object | **additionalProperties: false** | 只允许 name/quantity/owner_role，出现 price 等字段即校验失败，AI 不计算金额 |
| promotion_plan | array | 必填 | 宣传节奏 |
| promotion_plan[].day | string | 必填，正则 `^T[+-][0-9]+$` | 宣传时点，如 T-14、T+1 |
| promotion_plan[].channel | string | 必填，枚举 | 公众号 / 小红书 / 社群 / 朋友圈 / 小程序通知 / 站内通知 |
| promotion_plan[].action | string | 必填，minLength 1 | 宣传动作 |
| risks | array | 必填，**minItems 3** | 风险预案，至少 3 项 |
| risks[].risk | string | 必填，minLength 1 | 风险描述 |
| risks[].likelihood | string | 必填，枚举 | 低 / 中 / 高 |
| risks[].mitigation | string | 必填，minLength 1 | 应对措施 |
| signup_suggestion | object | 必填，additionalProperties: false | 报名建议 |
| signup_suggestion.mode | string | 必填，minLength 1 | 报名方式，如 定向邀请 / 公开报名 / 审核制 |
| signup_suggestion.capacity | integer | 必填，minimum 0 | 名额上限，非负整数 |
| signup_suggestion.waitlist | boolean | 必填 | 是否启用候补 |
| pending_items | array | 必填 | 待确认事项，项为 string |
| lint_issues | array | **可选** | 系统入队前写入的静态检查提示；提示词要求模型不输出该字段，仅作为可选属性保留；项为 {code, message} |
