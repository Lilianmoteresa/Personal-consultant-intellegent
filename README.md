# Personal consultant

从真实咨询对话提取专家如何提问、核对事实和修正意见。首个开发对象是婚恋领域的天书定位。

| Skill | 用途 |
|---|---|
| [personal-consultant](skills/personal-consultant/SKILL.md) | 整理来源、编译方法、管理分支和评测 |
| [consult-tianshu](skills/consult-tianshu/SKILL.md) | 基于天书定位案例的独立咨询视角，8 个主题、17 个问题 |

把这两个目录并列放入宿主的技能目录。可以直接试用 `$consult-tianshu 我们准备结婚，父母说能提供住房，应该要求对方也有房吗？`

## 本地运行

Python 3.9 以上。下列命令不需要私人数据库。

```bash
python3 skills/personal-consultant/scripts/mi.py inspect 天书定位
python3 skills/personal-consultant/scripts/mi.py ask 天书定位 --state '{"topics":["住房"],"answers":{"home_use":"未知","family_gate":"父母明确要求"}}'
python3 -m unittest discover -s tests
```

脚本执行条件分支。宿主模型负责理解自然语言。完整的素材导入见[采集与编译](skills/personal-consultant/references/intake.md)，处理已有归档需配置 MI_ROOT。浏览器可播放不代表平台允许或支持批量导出。

## 数据范围

这是公开仓库。提交代码、方法和合成示例。原声、逐句稿、私人画像、登录状态和含原始证据的生成包只保存在本机。历史 audio 目录的清单与当前代码发布分开，未上传音轨。首次使用说明 AI 身份。样本观察不能当作普遍规律、市场统计或真人承诺。

保留早期的[回听工具](src/review_queue.py)、[交叉转录格式](schemas/crosscheck.schema.json)和[工作流](docs/workflow.md)。
