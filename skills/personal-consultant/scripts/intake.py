"""Bridge exported captions/media and host-extracted semantic claims to a creator pack."""
from pathlib import Path
import sys,argparse,json,re,subprocess,tempfile
from mi import ROOT,canon,require,dump,loads,sha,compile_cases,publish,read_cards,HOLD

def captions(file):
    s=file.read_text(encoding='utf-8-sig').replace('\r','')
    def ms(t):
        sec=0.
        for part in t.replace(',','.').split(':'):sec=sec*60+float(part)
        return round(1000*sec)
    found=[]
    for block in re.split(r'\n\s*\n',s):
        m=re.search(r'([\d:,\.]+)\s+-->\s+([\d:,\.]+)[^\n]*\n(.+)',block,re.S)
        if m:found.append(dict(i=len(found),start_ms=ms(m[1]),end_ms=ms(m[2]),text=re.sub(r'<[^>]*>','',m[3]).strip()))
    require(found,'没有时间码，需带时间戳的字幕或音频')
    return found

def asr(src):
    w=ROOT/'work'
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([str(w/'bin/ffmpeg'),'-nostdin','-loglevel','error','-protocol_whitelist','file,pipe','-i',str(src.resolve()),'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le','-f','segment','-segment_time','15',tmp+'/%06d.wav'],check=True)
        import wave
        seg=[];count=0
        for file in sorted(Path(tmp).glob('*.wav')):
            with wave.open(str(file)) as f:frames=f.getnframes()
            p=subprocess.run([str(w/'funasr_llamacpp/llama-funasr-sensevoice'),'-m',str(w/'sensevoice-small-q8.gguf'),'-a',str(file)],check=True,capture_output=True,text=True)
            if p.stdout.strip():seg.append(dict(i=len(seg),start_ms=count//16,end_ms=(count+frames)//16,text=p.stdout.strip()))
            count+=frames
        require(seg,'未取得语音片段')
        return seg
def stage(profile,video,file):
    require(re.fullmatch('[a-zA-Z0-9_-]{1,100}',video),'作品编号应为字母数字、短横或下划线')
    require(file.is_file(),'请传入本地文件')
    segments=captions(file) if file.suffix.lower() in ('.vtt','.srt') else asr(file)
    return dict(profile=canon(profile),video_id=video,version=sha(dump(segments)),segments=segments)
def custom(folder):
    meta=loads(folder/'manifest.json');url=canon(meta['profile']);name=meta['creator']
    require(re.fullmatch(r'[\w .·-]{1,60}',name),'请用简短的账号显示名')
    cases=[];seen=set();versions=set();groups={};codes=set()
    for row in meta['items']:
        code=row['code']
        require(re.fullmatch('N[0-9]{2,5}',code),'新案例编号形如 N01')
        require(code not in codes,'重复案例编号')
        codes.add(code)
        source=loads(folder/(code+'.json'))
        require(canon(source['profile'])==url,'作者不一致')
        vid=source['video_id'];segments=source['segments']
        require(vid not in seen and sha(dump(segments)) not in versions,'重复作品或稿件')
        seen.add(vid);versions.add(sha(dump(segments)))
        split=row.get('split','dev')
        require(split in ('dev','replay','retired'),'未知分区')
        group=row.get('group',vid)
        require(groups.setdefault(group,split)==split,'同场咨询不能跨分区')
        if split!='dev':continue
        ev={};fields=[];links=[]
        for i,s in enumerate(segments):
            require(s['i']==i and 0<=s['start_ms']<s['end_ms'] and s['text'].strip(),'空片段或时码不合法')
        for i,attr in enumerate(row['fields'],1):
            subject,label,speaker,kind,meaning,start,end=attr
            require(speaker in ('博主','咨询者','不明') and label and subject and kind and meaning,'字段或说话人缺失')
            require(0<=start<=end<len(segments),'原文位置越界')
            key=f"{source['version']}#{start}-{end}"
            ev[key]=dict(version_id=source['version'],start_ms=segments[start]['start_ms'],end_ms=segments[end]['end_ms'],text=' '.join(s['text'] for s in segments[start:end+1]))
            fields.append(dict(id=i,subject=subject,field=label,speaker=speaker,kind=kind,meaning=meaning,evidence_ids=[key]))
        require({'博主','咨询者'}<={f['speaker'] for f in fields},'不是双向咨询，单向口播请另存')
        for a,r,b in row['links']:
            require(a!=b and 1<=a<=len(fields) and 1<=b<=len(fields) and r,'关系端点不合法')
            links.append(dict(source=a,target=b,relation=r))
        require(links,'缺少关系')
        cases.append(dict(code=code,native_id=vid,creator=name,fields=fields,links=links,evidence=ev))
    cards=read_cards(folder/'policy.txt')
    pack=compile_cases(name,url,cases,cards)
    require(len(pack['methods'])==len(cards)>0,'存在无来源或跨案例越界的策略')
    if (folder/'actions.txt').exists():
        from decision import compile_turns
        turns=list(compile_turns(cases,(folder/'actions.txt').read_text(encoding='utf8').splitlines(),name))
        require(turns,'空决策记录')
        pack['decisions']=turns
    return pack
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['stage','compile']);p.add_argument('input',type=Path);p.add_argument('--profile');p.add_argument('--video');p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    if args.mode=='stage':
        require(args.profile and args.video,'缺主页或作品编号')
        result=stage(args.profile,args.video,args.input)
        with args.out.open('x',encoding='utf8') as f:f.write(dump(result))
    else:print(publish(custom(args.input),args.out))
