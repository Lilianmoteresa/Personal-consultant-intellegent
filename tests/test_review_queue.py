import importlib.util
import unittest
from pathlib import Path


path = Path(__file__).resolve().parents[1] / "src" / "review_queue.py"
spec = importlib.util.spec_from_file_location("review_queue", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ReviewQueueTest(unittest.TestCase):
    def test_revenue_profit_conflict_is_prioritized(self):
        row = {"SenseVoice": "一年1000多万，收入还是利润？收入吧，利润。", "WhisperSmall": "一年1000多万收入"}
        score, reasons, _ = module.score_row(row)
        self.assertGreaterEqual(score, 11)
        self.assertIn("财务口径", reasons)
        self.assertIn("口径冲突", reasons)

    def test_health_is_sensitive(self):
        score, reasons, _ = module.score_row({"SenseVoice": "现在在吃抗抑药", "WhisperSmall": "现在在吃药"})
        self.assertGreaterEqual(score, 5)
        self.assertIn("健康敏感", reasons)

    def test_rank_is_review_priority_not_person_score(self):
        rows = [
            {"作品ID": "a", "开始秒": "0", "SenseVoice": "你好", "WhisperSmall": "你好"},
            {"作品ID": "b", "开始秒": "10", "SenseVoice": "年薪18万美元左右", "WhisperSmall": "年薪20万美元"},
        ]
        queue = module.build_queue(rows)
        self.assertEqual(len(queue), 1)
        self.assertEqual(queue[0]["作品ID"], "b")
        self.assertEqual(queue[0]["复核结论"], "待回听")


if __name__ == "__main__":
    unittest.main()
