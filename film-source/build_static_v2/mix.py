from edit import *
import numpy as np
R=48000
def read(p,fx='anull'):
 return np.frombuffer(sp.check_output([F,'-v','error','-i',str(p),'-vn','-af',fx,'-ar','48000','-ac','2','-f','f32le','-']),dtype='<f4').reshape(-1,2)
def ix(t):return round(t*R)
def seg(arr,a,b):return arr[ix(a):ix(b)]
def db(x):return round(float(10*np.log10(1e-10+np.mean(x**2))),1)
film=read('build_cinema_v11/score3/film.mp4')
music=read('build_cinema_v11/score3/dynamic.mp4')
V=Path('assets/voices_v11')
boy=read(W/'jimeng12.mp3')
shade=read(W/'jimeng14.mp3')
friend=read(V/'R08_好友B_普通话男声.wav')
mom=read(V/'R14_S04妈妈原声摘录.wav')
for a,b in [(161,163),(163.6,166),(285.6,286.4),(287,292),(347,351),(374,379),(84.7,88.3)]:print(a,db(seg(film,a,b)),db(seg(music,a,b)))
for x in (boy,shade,friend,mom):print(len(x)/R,db(x),db(x[-4800:]))
def fade(x,d=.015):
 x=x.copy()
 n=min(ix(d),len(x)//2)
 v=np.linspace(0,1,n)[:,None]
 x[:n]*=v;x[-n:]*=v[::-1]
 return x
def patch(a,b,repl,d=.06):
 x=seg(film,a,b)
 k=ix(d)
 v=np.ones((len(x),1),np.float32)
 v[:k,0]=np.linspace(0,1,k);v[-k:]=v[:k][::-1]
 x[:]+=v*(repl[:len(x)]-x)
def layer(dest,x,t,vol=1):
 dest[ix(t):ix(t)+len(x)]+=fade(x,.012)*vol
def save(path,x):
 sp.run([F,'-y','-v','error','-f','f32le','-ar','48000','-ac','2','-i','pipe:0','-af','alimiter=limit=0.92:level=0:latency=1','-c:a','pcm_s16le',str(path)],input=x.astype('<f4').tobytes(),check=True)
film=film.copy()
patch(163.48,166.36,seg(music,163.48,166.36))
layer(film,friend,163.65,1.2)
# Remove the early memory of the mother. Keep a continuous room tone and three footsteps.
room=seg(film,343.25,346.55)
patch(346.68,350.94,np.tile(room,(2,1))*.52,.16)
for t in (346.98,348.48,349.85):
 q=np.arange(24000)/R
 step=np.sin(2*np.pi*(68*q-24*q**2))*np.exp(-10*q)*np.minimum(q*120,1)
 layer(film,np.column_stack([step,step]),t,.095)
patch(373.35,379.12,seg(music,373.35,379.12)*.48,.32)
bed=seg(film,286.62,286.94)
fight=np.tile(fade(bed,.06),(24,1))[:ix(7.5)]*.23
layer(fight,boy,0,1.08)
def join(*xs):return np.concatenate([fade(x,.023) for x in xs])
out=join(film[:4466*2000],np.zeros((60000,2),np.float32),film[4466*2000:ix(287)],fight,film[ix(292):9143*2000],np.zeros((6000,2),np.float32),film[9143*2000:9254*2000])
assert len(out)==N*2000
layer(out,mom,base+23.42)
layer(out,shade,base+31.36,1.25)
save('/tmp/hwv2.wav',out)
# Per-scene reference audio for the prompt cards.
r12=read(V/'R12_争执待补录参考.wav').copy()
short=read(W/'jimeng12.mp3','atempo=1.18')
layer(r12,short,10.48)
save(W/'S12.wav',r12)
r14=np.zeros((39*R,2),np.float32)
layer(r14,mom,23.42);layer(r14,shade,31.36,1.25)
save(W/'S14.wav',r14)
chap=';FFMETADATA1\n'
markers=[(a,n) for a,b,n,p in edl if n in '001 011 03-2_1 023 036 043 07-3_1 059 068 080 091 100 110 122'.split()]
assert len(markers)==14
for g,(a,n),(b,_) in zip([g for g in data['groups'] if '-' not in g['id']],markers,markers[1:]+[(N,None)]):
 chap+=f"[CHAPTER]\nTIMEBASE=1/24\nSTART={a}\nEND={b}\ntitle=S{g['id']} · {g['title']}\n"
(W/'chapters.txt').write_text(chap)
sp.run([F,'-y','-v','error','-i','/tmp/hwv2-video.mp4','-i','/tmp/hwv2.wav','-f','ffmetadata','-i',str(W/'chapters.txt'),'-map','0:v','-map','1:a','-map_chapters','2','-c:v','copy','-c:a','aac','-b:a','256k','-movflags','+faststart',str(W/'film.mp4')],check=True)
