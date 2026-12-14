"""复制独立草稿并重连素材。先退出剪映专业版，再运行此文件。"""
import json,shutil,time,uuid,sys
from pathlib import Path
src=Path(__file__).resolve().parent/'友善小镇 V3 S01-S03'
root=Path(sys.argv[1]).expanduser().resolve() if len(sys.argv)>1 else Path.home()/'Movies/JianyingPro/User Data/Projects/com.lveditor.draft'
db=root/'root_meta_info.json'
if not root.is_dir():raise SystemExit('请指定剪映草稿根目录')
dst=root/src.name
if dst.exists():raise SystemExit('同名草稿已存在，已保留原草稿。')
def read(p):return json.loads(p.read_text())
def save(p,j):p.write_text(json.dumps(j,ensure_ascii=False,separators=(',',':')))
j=read(src/'draft_info.json')
for kind in ('videos','audios'):
 for m in j['materials'][kind]:
  f=Path(m['path']).name
  assert (src/'Resources'/f).is_file()
  m['path']=str(dst/'Resources'/f)
uid=str(uuid.uuid4()).upper()
now=time.time_ns()//1000
m=read(src/'draft_meta_info.json')
m.update(draft_id=uid,draft_name=dst.name,draft_root_path=str(root),draft_fold_path=str(dst),draft_cover=str(dst/'draft_cover.jpg'),draft_json_file=str(dst/'draft_info.json'),draft_new_version=j['new_version'],tm_draft_create=now,tm_draft_modified=now,tm_duration=j['duration'],draft_timeline_materials_size=sum(i.stat().st_size for i in (src/'Resources').iterdir()))
if db.exists():
 index=read(db)
 assert isinstance(index['all_draft_store'],list) and isinstance(index['draft_ids'],int)
 assert not any(x.get('draft_fold_path')==str(dst) for x in index['all_draft_store'])
shutil.copytree(src,dst)
for f in ('draft_content.json','draft_info.json'):save(dst/f,j)
save(dst/'draft_meta_info.json',m)
if db.exists():
 shutil.copy2(db,root/('root_meta_info.before-v3-'+str(now)+'.bak'))
 index['all_draft_store'].insert(0,{k:m[k] for k in m if k in {'draft_cover','draft_fold_path','draft_id','draft_json_file','draft_name','draft_new_version','draft_root_path','draft_timeline_materials_size','draft_type','tm_draft_create','tm_draft_modified','tm_draft_removed','tm_duration'}})
 index['draft_ids']+=1
 tmp=root/('v3-'+uid+'.tmp')
 save(tmp,index)
 tmp.replace(db)
print(dst)
