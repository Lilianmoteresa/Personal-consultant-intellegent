# Personal consultant

从真实咨询对话提取专家如何提问、核对事实和修正意见。首个开发对象是婚恋领域的天书定位。

| Skill | 用途 |
|---|---|
| [personal-consultant](skills/personal-consultant/SKILL.md) | 整理来源、编译方法、管理分支和评测 |
| [consult-tianshu](skills/consult-tianshu/SKILL.md) | 基于天书定位案例的独立咨询视角，8 个主题、17 个条件问题、21 种澄清动作 |

把这两个目录并列放入宿主的技能目录。可以直接试用 `$consult-tianshu 我们准备结婚，父母说能提供住房，应该要求对方也有房吗？`

## 从真实对话到可复测的子 Skill

主页与素材 → 去重分组 → 逐句转写 → 人物、事实与关系 → 决策动作与反馈 → 编译子技能 → 新样本盲测 → 错例复盘 → 反例回归

母技能保存[建构与评测全过程](skills/personal-consultant/references/learning-loop.md)、[决策字段](skills/personal-consultant/references/decisions.md)及[错误与改进记录](skills/personal-consultant/references/lessons.md)。具体博主的提问优先级、条件和语气放在各自子目录。当前只开发天书定位。

核心评测改用[按关键事实回放](skills/personal-consultant/references/inquiry.md)。关注能否主动问清并使用影响建议的依据。首问顺序只作风格参考。

本轮主动追问回放覆盖 4 条天书留出案例和 4 条外部来访者案例。每案最多四问。原版取得 12/31 项关键事实，修订后同题回归为 13/31。天书组两版均为 8/16。见[结果、错例及限制](skills/personal-consultant/references/lessons.md)。

历史两版在 12 例新咨询上做了[三轮回放](skills/personal-consultant/references/lessons.md#第-4-轮--三轮固定信息回放)。首问目标都命中 0/12，过程通过从 10/12 到 11/12，最终方向与取舍同时一致均为 5/11。发布版随后修正了首问顺序与取舍提示，尚待新样本验证。

## 本地运行

Python 3.9 以上。下列命令不需要私人数据库。

```bash
python3 skills/personal-consultant/scripts/mi.py inspect 天书定位
python3 skills/personal-consultant/scripts/mi.py ask 天书定位 --state '{"topics":["住房"],"answers":{"home_use":"未知","family_gate":"父母明确要求"}}'
python3 skills/personal-consultant/scripts/mi.py ask 天书 --state '{"signals":["role","business"]}'
python3 -m unittest discover -s tests
```

脚本执行条件分支。宿主模型负责理解自然语言。完整的素材导入见[采集与编译](skills/personal-consultant/references/intake.md)，处理已有归档需配置 MI_ROOT。浏览器可播放不代表平台允许或支持批量导出。

## 数据范围

这是公开仓库。提交代码、方法和合成示例。原声、逐句稿、私人画像、登录状态和含原始证据的生成包只保存在本机。历史 audio 目录的清单与当前代码发布分开，未上传音轨。首次使用说明 AI 身份。样本观察不能当作普遍规律、市场统计或真人承诺。

保留早期的[回听工具](src/review_queue.py)、[交叉转录格式](schemas/crosscheck.schema.json)和[工作流](docs/workflow.md)。
