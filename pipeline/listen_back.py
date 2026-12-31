# Independent voice check: transcribes every voice line and answer with a local speech model (free)
# and compares the words with production.json. Usage, from anywhere: python3 pipeline/listen_back.py <series>/episode-NN ...
# Needs: pip install faster-whisper, and the hosts huggingface.co and us.aws.cdn.hf.co; set HF_HUB_DISABLE_XET=1.
# Differences in spelling only (99 for ninety-nine, neighbors for neighbours) are not faults. Recheck real ones with medium.en.
import json,sys,glob,os,re
from faster_whisper import WhisperModel
m=WhisperModel("small.en",device="cpu",compute_type="int8")
def norm(s):
    s=s.lower().replace('’',"'").replace('—',' ').replace('-',' ')
    return re.sub(r"[^a-z0-9' ]",' ',s).split()
root='/home/user/content-studio/library/bible-stories/'
out={}
for ep in sys.argv[1:]:
    p=json.load(open(root+ep+'/production.json')); res=[]
    def g(pat):
        r=glob.glob(root+ep+'/'+pat); return os.path.relpath(r[0],root+ep) if r else pat
    items=[(g('voice/L%02d-*.mp3'%(i+1)),' '.join(x['text'] for x in l['parts'])) for i,l in enumerate(p['lines'])]
    items+=[(g('answers/A%02d-*.mp3'%(i+1)),a['text']) for i,a in enumerate(p['answers'])]
    for f,text in items:
        path=root+ep+'/'+f
        if not os.path.exists(path): res.append((f,'MISSING FILE')); continue
        import subprocess,numpy as np
        au=np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',path,'-f','f32le','-ac','1','-ar','16000','-'],capture_output=True).stdout,dtype=np.float32)
        segs,_=m.transcribe(au,beam_size=5); heard=' '.join(s.text for s in segs)
        a,b=norm(text),norm(heard)
        import difflib
        r=difflib.SequenceMatcher(None,a,b).ratio()
        if a!=b:
            ops=[(t,' '.join(a[i1:i2]),' '.join(b[j1:j2])) for t,i1,i2,j1,j2 in difflib.SequenceMatcher(None,a,b).get_opcodes() if t!='equal']
            res.append((f,round(r,3),ops))
    out[ep]={'files':len(items),'differ':res}
    print(ep,len(items),'files;',len(res),'differ',flush=True)
    for x in res: print('  ',x,flush=True)
json.dump(out,open('vcheck-%s.json'%os.getpid(),'w'),indent=1)
