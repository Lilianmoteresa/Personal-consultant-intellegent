"""Rank ASR chunks for human review; scores are priorities, never confidence."""

import argparse
import csv
import re
from difflib import SequenceMatcher
from pathlib import Path


NUMBER = re.compile(r"\d+(?:[.,]\d+)?|[一二三四五六七八九十百千万亿两零〇]+(?=元|块|岁|年|万|米|斤|个|刀|澳币|美刀)")
FINANCE = re.compile(r"收入|年薪|月薪|工资|利润|营收|营业额|存款|资产|负债|房产|现金流|税前|税后|万美|美元|澳元|A[789]\b", re.I)
AMBIGUOUS = re.compile(r"收入还是利润|收入吧.{0,8}利润|大概|左右|差不多|可能|不太清楚|估计")
HEALTH = re.compile(r"抑郁|抗抑|药物|停药|复发|生育|怀孕|诊断")


def normalize(text):
    return re.sub(r"[\s\W_]+", "", text or "").lower()


def score_row(row):
    sense = row.get("SenseVoice", "")
    whisper = row.get("WhisperSmall", "")
    both = sense + " " + whisper
    reasons = []
    score = 0
    if FINANCE.search(both):
        score += 5
        reasons.append("财务口径")
    if NUMBER.search(both):
        score += 3
        reasons.append("含数值")
    if AMBIGUOUS.search(both):
        score += 3
        reasons.append("原话有估计或口径冲突")
    if HEALTH.search(both):
        score += 5
        reasons.append("健康敏感")
    similarity = SequenceMatcher(None, normalize(sense), normalize(whisper)).ratio()
    if similarity < 0.55:
        score += 3
        reasons.append("双模型差异大")
    elif similarity < 0.75:
        score += 1
        reasons.append("双模型有差异")
    if not whisper.strip():
        score += 2
        reasons.append("Whisper 缺失")
    return score, "；".join(reasons), round(similarity, 3)


def build_queue(rows):
    result = []
    for row in rows:
        score, reasons, similarity = score_row(row)
        if score:
            result.append({
                "作品ID": row.get("作品ID", ""),
                "博主": row.get("博主", ""),
                "开始秒": row.get("开始秒", ""),
                "结束秒": row.get("结束秒", ""),
                "优先分": score,
                "入队原因": reasons,
                "双模型相似度": similarity,
                "SenseVoice": row.get("SenseVoice", ""),
                "WhisperSmall": row.get("WhisperSmall", ""),
                "画面OCR": row.get("画面OCR", ""),
                "人工原话": "",
                "说话人": "",
                "数值口径": "",
                "复核结论": "待回听",
            })
    return sorted(result, key=lambda x: (-x["优先分"], x["作品ID"], float(x["开始秒"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    with args.input.open(encoding="utf-8-sig", newline="") as file:
        queue = build_queue(csv.DictReader(file))
    with args.output.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(queue[0]) if queue else [])
        if queue:
            writer.writeheader()
            writer.writerows(queue)
    print(f"{len(queue)} chunks queued for human review")


if __name__ == "__main__":
    main()
