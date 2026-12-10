# 工具决策记录

## 2026-12-09：首批 ASR

- **输入**：五位博主首批 21 条音轨，共约 96 分钟；抽样 20 段、237 秒做对照。
- **已测**：Whisper Small 与 SenseVoiceSmall（本机 GGUF Q8 runtime）。SenseVoice 在抽样里对年份、身高和部分行业词更可读；20 段总运行时间约 5.23 秒。没有人工金标准，因此不宣称 CER 改善幅度。
- **采用**：SenseVoice 作主转录，Whisper Small 作独立对照。21 条重跑后为 396 个 15 秒块。视频字幕 OCR 仅作证据线索。
- **仍有问题**：金额单位、说话人、`18/20 万美元`、`1000 多万` 的收入/利润，以及字幕 OCR 误字。
- **待测**：[Qwen3-ASR](https://github.com/QwenLM/Qwen3-ASR) 的 [MLX 实现](https://github.com/moona3k/mlx-qwen3-asr)；本次权重下载失败，不能纳入优劣结论。
- **下次动作**：完成数字与角色的人工金标准片段，复测 SenseVoice/Whisper/Qwen3；对上游项目先用适配器，确有实现缺陷再 fork。

第三方源码和模型权重有各自的许可；本仓库没有复制它们的源码或权重。
