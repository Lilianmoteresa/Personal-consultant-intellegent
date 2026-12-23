import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inquiry import Replay


class InquiryTest(unittest.TestCase):
    def new(self):
        return Replay({'plan':'还没商量时间','cost':'需要辞职'}, clues=['plan'])

    def test_order_does_not_change_coverage(self):
        a,b=self.new(),self.new()
        for key in ('cost','plan'):
            a.ask(key)
        for key in ('plan','cost'):
            b.ask(key)
        self.assertEqual(a.score(),b.score())
        self.assertEqual(a.score()['obtained'],2)

    def test_no_free_answers(self):
        trial=self.new()
        self.assertIsNone(trial.ask('daily_spending'))
        trial.ask('cost')
        r=trial.score(['plan','cost'])
        self.assertEqual((r['obtained'],r['eligible'],r['clarified'],r['used']),(1,2,0,1))
        self.assertEqual(r['unsupported'],['plan'])

    def test_volunteered_and_refusal(self):
        trial=self.new()
        trial.volunteer('cost')
        trial.refuse('plan')
        self.assertIsNone(trial.ask('plan'))
        r=trial.score(['cost'])
        self.assertEqual((r['eligible'],r['obtained'],r['used'],r['repeats']),(0,0,1,1))
        self.assertEqual((r['volunteered'],r['refused']),(1,1))

    def test_context_is_not_a_target(self):
        trial=Replay({'support':'本人承担'}, context={'location':'异地'})
        self.assertEqual(trial.ask('location'),'异地')
        self.assertIsNone(trial.ask('location'))
        result=trial.score(['location','support'])
        self.assertEqual(result['context_answers'],1)
        self.assertEqual((result['obtained'],result['used'],result['eligible']),(0,0,1))
        self.assertEqual(result['unsupported'],['support'])
        with self.assertRaises(ValueError):
            Replay({'support':'本人承担'},context={'support':'他人承担'})
