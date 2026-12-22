import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import mi
from decision import dialogue_act, compile_turns


class InterviewTest(unittest.TestCase):
    def setUp(self):
        self.pack = mi.make('天书')

    def test_probe_order(self):
        r = mi.interview(self.pack, dict(topics=['地域'],signals=['role','business']))
        self.assertEqual(r['ask']['key'], 'role')
        self.assertFalse(r['provisional'])

    def test_correction(self):
        r = mi.interview(self.pack, dict(signals=['role'],clarified={'business':'业务清楚','role':'受雇'}))
        self.assertEqual(r['withdrawn'], ['business'])
        self.assertNotIn('business',r['effects'])
        self.assertIn('business',r['reported_clarifications'])

    def test_refusal(self):
        r = mi.interview(self.pack, dict(signals=['family'],clarified={'family':'跳过'}))
        self.assertIsNone(r['ask'])
        self.assertIn('不作推断',r['effects']['family'])

    def test_ambiguous_home(self):
        r = mi.interview(self.pack, dict(topics=['住房'],answers={'home_use':'未知','family_gate':'父母明确要求'}))
        self.assertEqual(r['ask']['key'],'support_terms')

    def test_purpose_over_form(self):
        self.assertTrue(dialogue_act('博主','核对理解','反问')['evaluate_next_question'])
        self.assertFalse(dialogue_act('博主','表达观点','反问')['followup'])
        act = dialogue_act('咨询者','请求解释','反问')
        self.assertTrue(act['followup'])
        self.assertFalse(act['evaluate_next_question'])

    def test_every_probe(self):
        table = mi.loads(mi.SK.parent/'consult-tianshu/references/probes.json')
        self.assertEqual(len({p['key'] for p in table}),21)
        for p in table:
            key = p['key']
            for label,text in p['branches'].items():
                r = mi.interview(self.pack,dict(signals=[key],clarified={key:label}))
                self.assertEqual(r['effects'][key],text)

    def test_timing(self):
        case = dict(creator='示例',code='X01',native_id='sample',fields=[],evidence={})
        for i,(who,meaning) in enumerate([('咨询者','家里有房'),('博主','能住吗'),
                                           ('咨询者','不能'),('博主','另找住处')]):
            case['fields'].append(dict(speaker=who,subject='家庭',field='住房',
                                       kind='转述',meaning=meaning,evidence_ids=[str(i)]))
            case['evidence'][str(i)] = dict(start_ms=i*20,end_ms=i*20+10,text=meaning,version_id='v1')
        def compile_one():
            return next(compile_turns([case],['X01 1 2 3 4 核对|能否住|可能不能|确认|改判|另找住处|核对理解|直接问'],'示例'))
        self.assertEqual(compile_one()['later'][0]['meaning'],'另找住处')
        case['evidence']['3'].update(start_ms=12,end_ms=18)
        self.assertFalse(compile_one()['later'])
        self.assertTrue(compile_one()['prior'])
        case['evidence']['0'].update(start_ms=60,end_ms=70)
        with self.assertRaises(ValueError):
            compile_one()

    def test_profile_only_and_existing_constraint(self):
        r = mi.interview(self.pack, dict(intake='profile_only',signals=['price']))
        self.assertEqual(r['ask']['key'],'preference')
        r = mi.interview(self.pack, dict(signals=['price']))
        self.assertEqual(r['ask']['key'],'price')

    def test_old_misses_and_skip(self):
        for key in 'funding stage perspective open_event specific authority contrast price owned city'.split():
            self.assertEqual(mi.interview(self.pack,dict(signals=[key]))['ask']['key'],key)
            self.assertIsNone(mi.interview(self.pack,dict(signals=[key],clarified={key:'跳过'}))['ask'])

    def test_session_denominators(self):
        from session_score import score
        data={'one':dict(a='01111-0111',b='11111-1111',note='no direction',
                         exclude={'direction':'unclear'})}
        result=score(data)
        self.assertEqual(result['position']['n'],0)
        self.assertEqual(result['process']['b'],1)
        self.assertEqual(result['first']['gained'],1)
        data['one']['a']='0111110111'
        with self.assertRaises(ValueError):
            score(data)
