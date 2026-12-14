from pathlib import Path
import os,json,re,subprocess as sp,concurrent.futures as cf
from imageio_ffmpeg import get_ffmpeg_exe
W=Path(__file__).resolve().parent
os.chdir(W.parent)
F=get_ffmpeg_exe()
data=json.loads(Path('docs/video_prompts/records.js').read_text().split('=',1)[1].strip().rstrip(';'))
rows={r['name']:r for g in data['groups'] for r in g['rows']}
cuts={}
def put(f,n):
 assert f not in cuts
 cuts[f]=(n,rows[n].get('storyboard') or rows[n]['still'])
for n,r in rows.items():
 if r.get('used') and r['used'][0][0]<8210:
  f=r['used'][0][0]
  if n=='03-2_3':f=1358
  if n=='090':f=5944
  if n=='033':f=2018
  if n=='105':f=6995
  put(f+30*(f>=4466)+60*(f>=6995),n)
cuts[576]=('title','assets/credits_v8/title.png')
for f,n in [(328,'008A'),(1310,'03-2_2A'),(2351,'037A'),(4466,'067A'),(5998,'090A')]:put(f,n)
for r in rows.values():
 if r['name'] in ['14-2_1']:continue
 if re.fullmatch('12[2-9]|13[0-7]A?',r['name']):put(8300+round(24*r['start']),r['name'])
cuts[9236]=('black',None)
cuts[9272]=('end','assets/credits_v8/end.png')
N=9347
starts=sorted(cuts)
edl=[[f,b,*cuts[f]] for f,b in zip(starts,starts[1:]+[N])]
assert min(b-a for a,b,*_ in edl)>=8
(W/'cuts.json').write_text(json.dumps(edl,ensure_ascii=False,indent=1))
(W/'positions.js').write_text('window.staticV2Frames='+json.dumps({n:a for a,b,n,p in edl if n in rows})+';\n')
def render():
 def still(p):
  if not p:return bytes([16])*1555200+bytes([128])*777600
  return sp.check_output([F,'-v','error','-threads','1','-filter_threads','1','-i',p,'-vf','scale=1440:1080:force_original_aspect_ratio=increase:flags=lanczos:out_color_matrix=bt709,crop=1440:1080,setsar=1,format=yuv420p','-frames:v','1','-f','rawvideo','-'])
 cmd=[F,'-y','-v','error','-f','rawvideo','-pix_fmt','yuv420p','-s','1440x1080','-framerate','24','-i','pipe:0','-vf','ass=build_static_v2/lines.ass','-c:v','libx264','-preset','superfast','-threads','7','-crf','15','-g','72','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','/tmp/hwv2-video.mp4']
 with cf.ThreadPoolExecutor(4) as pool,sp.Popen(cmd,stdin=sp.PIPE) as enc:
  for (a,b,n,p),frame in zip(edl,pool.map(still,[x[-1] for x in edl])):
   assert len(frame)==2332800
   for _ in range(b-a):enc.stdin.write(frame)
  enc.stdin.close()
  assert enc.wait()==0
def cues(path):
 for part in Path(path).read_text(encoding='utf-8-sig').strip().split('\n\n'):
  i,t,*s=part.splitlines()
  def sec(h):
   a,b,c=h.replace(',','.').split(':')
   return int(a)*3600+int(b)*60+float(c)
  yield int(i),*map(sec,t.split(' --> ')),''.join(s)
def stamp(t):
 h=round(t*100)
 return f'0:{h//6000:02d}:{h//100%60:02d}.{h%100:02d}'
subs=[]
for i,a,b,s in cues('review_v11/友善小镇.srt'):
 if i in [57,58,59,68]:continue
 dt=1.25*(i>=41)+2.5*(i>=60)
 if i==35:a,b,s=163.64,165.32,'“别这么盯着我看。”'
 subs.append((a+dt,b+dt,s))
for i,a,b,s in cues(W/'jimeng12.srt'):subs.append((288.25+a,288.25+b,'“'+s+'”'))
base=8300/24
subs.extend([(base+23.42,base+27.22,'“你呀，总是把最喜欢的留到最后。”'),(base+32.16,base+36.28,'“我也总是把最喜欢的留到最后。”')])
head=Path('build_cinema_v13s/lines.ass').read_text().split('Dialogue:')[0]
(W/'lines.ass').write_text(head.replace('PingFang SC','Heiti SC')+''.join(f'Dialogue: 0,{stamp(a)},{stamp(b)},Film,,0,0,0,,{s}\n' for a,b,s in sorted(subs)))
if __name__=='__main__':render()
