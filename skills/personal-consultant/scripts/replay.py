"""Local paired evaluation with immutable-by-convention phases. Python 3.9+."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from mi import canon, require, loads, dump

RULE = ('切点后45秒，首个博主向咨询者求取新信息或核对假设的动作。'
        '按主体、时点、目标判定，晚问或只同主题计零。无明确目标、角色不清、口播单列。')


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, data):
    with p.open('x', encoding='utf8') as f:
        f.write(dump(data))


def seal(folder, paths, name):
    write(folder/name, {str(p.resolve()):digest(p) for p in paths})


def verify(folder, name):
    for path, checksum in loads(folder/name).items():
        require(digest(Path(path)) == checksum, '冻结文件变化 '+Path(path).name)


def version(skill):
    require((skill/'SKILL.md').is_file(), '缺技能入口')
    return {str(p.relative_to(skill)):digest(p) for p in sorted(skill.rglob('*'))
            if p.is_file() and '__pycache__' not in p.parts and not p.name.startswith('.')}


def freeze(batch, folder, old, new):
    manifest = batch/'manifest.json'
    m = loads(manifest)
    files = [manifest]
    index, prefix, groups, seen, samples = {}, {}, {}, set(), []
    for item in m['items']:
        code = item['code']
        require(re.fullmatch('N[0-9]{2,5}',code) and code not in seen,'无效或重复编号')
        seen.add(code)
        p = batch/(code+'.json')
        files.append(p)
        source = loads(p)
        require(canon(source['profile']) == canon(m['profile']), '作者不匹配')
        group = item.get('group',source['video_id'])
        split = item['split']
        require(split in ('dev','retired','replay'), '缺分区')
        require(groups.setdefault(group,split) == split, '同场咨询跨分区')
        rows = source['segments']
        require(rows and all(r['text'].strip() and 0 <= r['start_ms'] < r['end_ms']
                             for r in rows), '无有效文本或时码')
        require(all(a['start_ms'] <= b['start_ms'] for a,b in zip(rows,rows[1:])), '时码倒序')
        text = re.sub(r'\W+','',''.join(r['text'] for r in rows))
        grams = {text[i:i+8] for i in range(len(text)-7)}
        require(grams, '样本过短')
        for vid, prior, prev, other in samples:
            if 'replay' in (prev, split):
                require(source['video_id'] != vid and other != group and
                        len(grams & prior)/min(len(grams),len(prior)) <= 0.25, '留出作品或文字疑似重复')
        samples.append((source['video_id'],grams,split,group))
        if split != 'replay':
            continue
        cut = item['cut_ms']
        require(any(cut <= r['start_ms'] < cut+45000 for r in rows), '无后文')
        key = 'Q%03d'%(len(prefix)+1)
        prefix[key] = ' '.join(r['text'] for r in rows if r['end_ms']<=cut)[-600:]
        require(prefix[key],'无前文')
        index[key] = dict(file=str(p.resolve()),cut=cut)
    require(index, '没有留出作品')
    folder.mkdir(parents=True,exist_ok=False)
    write(folder/'prefix.json',prefix)
    write(folder/'private.json',dict(rule=RULE,index=index,skills=[
        dict(path=str(path.resolve()),files=version(path)) for path in (old,new)]))
    seal(folder,files+[folder/'prefix.json',folder/'private.json'],'freeze.json')


def reveal(folder):
    verify(folder,'freeze.json')
    meta = loads(folder/'private.json')
    pred = [folder/'a.json',folder/'b.json']
    for path,skill in zip(pred,meta['skills']):
        require(version(Path(skill['path'])) == skill['files'],'技能已变更')
        forecasts = loads(path)
        require(forecasts.keys() == meta['index'].keys() and
                all(v['question'].strip() and v['target'].strip() for v in forecasts.values()),'预测不全')
    seal(folder,pred+[folder/'freeze.json'],'lock.json')
    truth = {}
    for key,item in meta['index'].items():
        truth[key]=[r for r in loads(Path(item['file']))['segments']
                    if item['cut'] <= r['start_ms'] < item['cut']+45000]
    write(folder/'truth.json',truth)
    seal(folder,[folder/'truth.json',folder/'lock.json'],'evidence.json')


def summarize(labels):
    out = dict(total=len(labels),scorable=0,excluded=0,old=0,new=0,gained=0,lost=0,
               failures={},exclusions={})
    for key,row in labels.items():
        if row.get('exclude'):
            require('a' not in row and 'b' not in row,'排除项不可打分')
            out['excluded']+=1
            reason=row['exclude']
            out['exclusions'][reason]=out['exclusions'].get(reason,0)+1
            continue
        a,b=row['a'],row['b']
        require(row['gold'].strip() and type(a) is int and type(b) is int and
                a in (0,1) and b in (0,1),'评分需为 0 或 1')
        out['scorable']+=1
        out['old']+=a
        out['new']+=b
        out['gained']+=int(b>a)
        out['lost']+=int(a>b)
        if not b or not a:
            require(all(row.get(k,'').strip() for k in ('cause','change','regression','scope')),
                    key+' 缺少错因、修改、反例或归属')
            if not b:
                cause=row['cause']
                out['failures'][cause]=out['failures'].get(cause,0)+1
    return out


def report(folder):
    for name in ('evidence','lock','freeze'):
        verify(folder,name+'.json')
    labels = loads(folder/'labels.json')
    require(labels.keys()==loads(folder/'prefix.json').keys(),'不得漏评')
    result=summarize(labels)
    write(folder/'report.json',result)
    write(folder/'badcases.json',{k:v for k,v in labels.items() if 'cause' in v})
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['freeze','reveal','report'])
    parser.add_argument('folder',type=Path)
    for opt in ('batch','old','new'):
        parser.add_argument('--'+opt,type=Path)
    args=parser.parse_args()
    if args.action=='freeze':
        require(args.batch and args.old and args.new,'需要 --batch --old --new')
        freeze(args.batch,args.folder,args.old,args.new)
    elif args.action=='reveal':
        reveal(args.folder)
    else:
        print(dump(report(args.folder)))
