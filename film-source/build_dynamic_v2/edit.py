"""Assemble 24fps 4:3 rough cut. Drop approved takes in sources/Sxx.mp4 and rerun."""
from pathlib import Path
import os, json, re, subprocess as sp
from imageio_ffmpeg import get_ffmpeg_exe
W=Path(__file__).resolve().parent
os.chdir(W.parent)
F=get_ffmpeg_exe()
groups=json.loads(Path('docs/video_prompts/records.js').read_text().split('=',1)[1].strip().rstrip(';'))['groups']
jobs=[dict(scene='S'+g['id'],duration=g['rows'][-1]['end'],prompt=g['promptPath'],refs=g['refs']+[g['audio']],boards={r['name']:r['storyboard'] for r in g['rows'] if r.get('storyboard')}) for g in groups if g['id'].isdigit() and g['id'] not in ('01','08')]
assert len(jobs)==12 and all(Path(r).is_file() for j in jobs for r in j['refs']+[j['prompt']])
(W/'jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2))
ch=Path('build_static_v2/chapters.txt')
times=[(int(a),int(b),n) for a,b,n in re.findall(r'START=(\d+)\nEND=(\d+)\ntitle=(S\d+)',ch.read_text())]
assert len(times)==14
# The original 20s plaza take cuts to the pair at frame 385.
# Preserve the first 375 frames of the retimed cut and move all later chapters.
removed=93
chapters=re.sub(r'(START|END)=(\d+)',lambda m:m[1]+'='+str(int(m[2])-(removed if int(m[2])>=3810 else 0)),ch.read_text())
ch=W/'chapters.txt'
ch.write_text(chapters)
sources=['build_cinema_v11/score3/dynamic.mp4','build_static_v2/film.mp4']
durations={j['scene']:j['duration'] for j in jobs}
durations['S01']=24
durations['S07']=385/24
filters=[];join=[];info=[]
for i,(a,b,n) in enumerate(times):
 f=W/'sources'/(n+'.mp4')
 size=b-a-(removed if n=="S07" else 0)
 if n=='S08' and (W/'S08.mp4').is_file():
  k=len(sources);sources.append(str(W/'S08.mp4'));kind='HappyWan · 即梦'
  # Keep speech at real time and remove only the silent hold before the intertitle.
  body=size-30
  assert 24*26.4 < body <= 672
  v=f"[{k}:v]fps=24,select='lt(n,{body})+between(n,672,701)',setpts=N/24/TB,setsar=1"
  au=f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=end_sample={body*2000},asetpts=PTS-STARTPTS'
 elif n=='S09':
  # Keep the complete lunch and bike race, then the existing 27-frame corridor insert.
  assert f.is_file()
  k=len(sources);sources.extend([str(f),str(W/'sources/S03.mp4')])
  kind='HappyWan · 即梦 · 走廊回闪'
  flash=27
  body=size-flash
  speed=durations[n]*24/body
  filters.append(f'[{k}:v]setpts=(PTS-STARTPTS)/{speed},fps=24,scale=640:480:force_original_aspect_ratio=increase,crop=640:480,setsar=1,format=yuv420p,tpad=stop_mode=clone:stop=2,trim=end_frame={body},setpts=N/24/TB[lunch]')
  filters.append(f'[{k+1}:v]trim=start_frame=80:end_frame=107,setpts=PTS-STARTPTS,fps=24,scale=640:480:force_original_aspect_ratio=increase,crop=640:480,setsar=1,format=yuv420p[hall]')
  v='[lunch][hall]concat=n=2:v=1:a=0,setpts=N/24/TB'
  filters.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,atempo={speed},apad,atrim=end_sample={body*2000},afade=t=out:st={body/24-.28}:d=0.28,apad,atrim=end_sample={size*2000}[raceaudio]')
  filters.append(f'[0:a]atrim=start_sample={(a-30)*2000}:end_sample={(b-30)*2000},asetpts=PTS-STARTPTS,volume=0.48,afade=t=out:st=25:d=1.3[racescore]')
  au='[raceaudio][racescore]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.96:level=false:latency=true'
 elif n=='S08':
  kind='留空';v='color=black:s=640x480:r=24';au='anullsrc=r=48000:cl=stereo'
 elif f.is_file():
  k=len(sources);sources.append(str(f));kind='HappyWan 官网'
  frames={'S01':576,'S14':936}.get(n,size)
  speed=durations[n]*24/frames
  v=f'[{k}:v]setpts=(PTS-STARTPTS)/{speed},fps=24,scale=640:480:force_original_aspect_ratio=increase,crop=640:480,setsar=1,format=yuv420p'
  if n=='S05':
   # Reorder at delivery fps. Keep the continuous narration and score intact.
   spans=[(0,83),(133,221),(92,133),(221,337),(83,92)]
   assert sorted(x for lo,hi in spans for x in range(lo,hi))==list(range(size))
   filters.append(v+',split=5'+''.join(f'[dunn{j}]' for j in range(5)))
   for j,(lo,hi) in enumerate(spans):
    filters.append(f'[dunn{j}]trim=start_frame={lo}:end_frame={hi},setpts=PTS-STARTPTS[shot{j}]')
   v=''.join(f'[shot{j}]' for j in range(5))+'concat=n=5:v=1:a=0,setpts=N/24/TB'
  if frames<size:
   filters.append(v+f',tpad=stop_mode=clone:stop_duration=1,trim=end_frame={frames},setpts=PTS-STARTPTS[body{i}]')
   filters.append(f'[1:v]trim=start_frame={a+frames}:end_frame={b},setpts=PTS-STARTPTS,scale=640:480,setsar=1,format=yuv420p[card{i}]')
   v=f'[body{i}][card{i}]concat=n=2:v=1:a=0'
  offset=a-(90 if n>='S13' else 30 if n>='S10' else 0)
  filters.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,asetpts=PTS-STARTPTS,atempo={speed},apad,atrim=end_sample={frames*2000},afade=t=out:st={frames/24-.055}:d=0.05,apad,atrim=end_sample={size*2000}[sync{i}]')
  filters.append(f'[0:a]atrim=start_sample={offset*2000}:end_sample={(offset+size)*2000},asetpts=PTS-STARTPTS,volume=0.48[score{i}]')
  au=f'[sync{i}][score{i}]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.96:level=false:latency=true'
 else:
  kind='静态分镜暂代'
  v=f'[1:v]trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS,scale=640:480,setsar=1'
  au=f'[1:a]atrim=start_sample={a*2000}:end_sample={b*2000},asetpts=PTS-STARTPTS'
 filters+=[v+f',format=yuv420p,tpad=stop_mode=clone:stop_duration=5,trim=end_frame={size},setpts=PTS-STARTPTS[v{i}]',au+f',apad,atrim=end_sample={size*2000},afade=t=in:d=0.01,afade=t=out:st={size/24-.03}:d=0.03[a{i}]']
 join.append(f'[v{i}][a{i}]')
 start=a-(removed if n>="S08" else 0)
 info.append([n,start,start+size,kind])
filters+=[''.join(join)+'concat=n=14:v=1:a=1[v][a]']
cmd=[F,'-v','error','-y']
for src in sources:cmd+=['-i',src]
sp.run(cmd+['-f','ffmetadata','-i',str(ch),'-filter_complex',';'.join(filters),'-map','[v]','-map','[a]','-map_chapters',str(len(sources)),'-c:v','libx264','-crf','17','-preset','veryfast','-g','48','-r','24','-c:a','aac','-b:a','192k','-movflags','+faststart',str(W/'render.mp4')],check=True)
(W/'render.mp4').replace(W/'film.mp4')
(W/'timeline.js').write_text('window.dynamicCuts='+json.dumps(info,ensure_ascii=False)+';\n')
