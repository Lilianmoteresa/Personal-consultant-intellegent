import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import replay
import intake


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d=Path(tmp.name)
        self.run_dir=self.d/'trial'
        self.old,self.new=self.d/'old',self.d/'new'
        for p in (self.old,self.new):
            p.mkdir()
            (p/'SKILL.md').write_text(p.name)
        profile='https://example.org/teacher'
        items=[dict(code='N01',split='dev',group='dev',
                    fields=[['家人','住房','咨询者','自述','父母有房',0,0],
                            ['本人','使用权','博主','核实','能否居住',1,1],
                            ['本人','使用权','咨询者','自述','不能住',2,2]],
                    links=[[3,'回答',2]]),
               dict(code='N02',split='replay',group='new',cut_ms=10)]
        self.manifest=dict(creator='示例',profile=profile,items=items)
        replay.write(self.d/'manifest.json',self.manifest)
        for code,texts in [('N01',['父母有一套住房','他们同意让你长期居住吗','不方便']),
                           ('N02',['我们准备跨城市工作','两人如何商量的','计划还没定'])]:
            seg=[dict(i=i,start_ms=i*10,end_ms=i*10+9,text=t) for i,t in enumerate(texts)]
            replay.write(self.d/(code+'.json'),dict(video_id=code,profile=profile,version='v1',segments=seg))
        (self.d/'policy.txt').write_text('住房|home|-|N01.2|4 1|可以住吗|核实承诺|能=核实条件|不能=找备选')
        (self.d/'actions.txt').write_text('N01 1 2 3 - 核对|条件|未必可住|核实|改判|考虑备选|核对理解|直接问')

    def freeze(self):
        replay.freeze(self.d,self.run_dir,self.old,self.new)

    def forecasts(self):
        for name in ('a','b'):
            replay.write(self.run_dir/(name+'.json'),{'Q001':dict(question='怎么商量的',target='协商')})

    def test_lifecycle(self):
        pack=intake.custom(self.d)
        self.assertEqual(list(pack['videos']),['N01'])
        self.assertEqual(pack['decisions'][0]['id'],'N01.2')
        self.freeze()
        self.assertNotIn('商量',(self.run_dir/'prefix.json').read_text())
        self.forecasts()
        replay.reveal(self.run_dir)
        replay.write(self.run_dir/'labels.json',{'Q001':dict(gold='协商',a=1,b=1)})
        self.assertEqual(replay.report(self.run_dir)['scorable'],1)

    def test_modified_skill(self):
        self.freeze()
        self.forecasts()
        (self.old/'SKILL.md').write_text('changed')
        with self.assertRaises(ValueError):
            replay.reveal(self.run_dir)

    def test_leakage(self):
        self.manifest['items'][1]['group']='dev'
        (self.d/'manifest.json').write_text(json.dumps(self.manifest))
        for fn in (self.freeze,lambda:intake.custom(self.d)):
            with self.assertRaises(ValueError):
                fn()

    def test_must_analyze_miss(self):
        with self.assertRaises(ValueError):
            replay.summarize({'q':dict(gold='目标',a=0,b=0)})

    def test_retained_errors_and_loss(self):
        result=replay.summarize({'q':dict(gold='目标',a=1,b=0,cause='顺序',scope='子',
                                          change='核对前提',regression='已知不问'),
                                 'r':dict(exclude='无来访者')})
        self.assertEqual((result['lost'],result['excluded']),(1,1))
