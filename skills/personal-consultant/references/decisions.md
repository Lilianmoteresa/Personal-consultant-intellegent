# 决策记录与回放

每次选择一个博主动作作为锚点。在本地按视频对齐已有字段，区分提问前所知、博主动作、当事人回应和后续证据。先看前文填信息缺口，再用后文核对。博主没说自己的理由时，只能将解释记为分析者的假设。历史全文整理的样本只供开发，须另留新视频做盲测。

用 UTF-8 纯文本每行标一个决策。前五列以空格分隔，分别为案例代码、已知字段、博主动作、咨询者回应、相关结果。编号从 1 起算，引用该案例 fields 的顺序。多项用英文逗号，缺失用短横线。最后六格用竖线隔开，分别是动作类型、信息缺口、假设、目的、判断变化、继续或停止的理由。合成示例见下。

```text
X01 1 2 3 4 核对|是否承诺提供住房|有房未必可住|确认使用条件|改判|撤回双方已有稳定住处的前提
```

```bash
python3 scripts/decision.py review_graph.jsonl notes.txt 天书定位 decisions.jsonl
```

每行输出一个 decision-turn/v1。输入案例含 creator、code、native_id、fields、evidence。字段含 speaker、subject、field、kind、meaning、evidence_ids。证据按 ID 索引，保留 version_id、start_ms、end_ms 和非空 text。合成输入可看仓库 tests/test_consultant.py。

| 字段 | 读取方式 |
|---|---|
| known / prior | 已有信息和早于提问的判断 |
| action / feedback | 博主做了什么、来访者如何回应。保留主体、说话人、版本与毫秒范围 |
| unordered_or_interim / later | 回应尚未结束或时间难分的材料单列。更晚出现的字段仍需看说话人，不代表存在因果 |
| interpretation | 分析者给出的六项解释，全部与证据分开 |
| overlap / replay_refs | 时间窗交叠时不能从片段先后推出精确顺序。回放前文只允许取 replay_refs 中的字段，禁止读取解释或答案 |

示例中的身份、事实、推断均不可移植到真实用户。咨询时先按当前叙述提取本轮仍相关的 signals，从高到低排列。依次按最近线索、能否改变方向、表内顺序确定优先级。澄清回答放入 clarified。用户改口后替换原值，删除不再相关的信号。withdrawn 中的旧回答保留来源，但不能继续决定建议。主题表的回答另放 answers。

```bash
python3 scripts/mi.py ask 天书 --state '{"topics":["地域"],"signals":["role","business"]}'
python3 scripts/mi.py ask 天书 --state '{"topics":["地域"],"signals":["role"],"clarified":{"role":"受雇","business":"业务清楚"}}'
```

盲测时先按作者和作品去重并排除开发集和旧测评。冻结技能、前文、评分标准，独立生成每例一个目标，锁定预测后揭开后文。每次更新需同时报告可评分数、排除原因、改对和改错。见同目录 lessons.md。

末尾可追加两个标注，格式为 `|核对理解|反问`。第一项支持补充事实、核对理解、探索取舍、挑战假设、请求解释、表达观点、提供选择、未判定。第二项支持直接问、反问、陈述、未判定。未标时均为未判定。dialogue_act 保存提问方向、形式和功能，followup 表示是否追问。脚本也支持单独标注咨询者的追问。只有博主主动求证的问句计入博主下一问测评。
