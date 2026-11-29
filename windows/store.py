import hashlib,json,sqlite3,time,uuid,threading
from pathlib import Path
LIMIT=5000
PREFIX='同步冲突副本 · '
def uid(s):return str(uuid.UUID(bytes=hashlib.md5(s.encode('utf-8')).digest(),version=3))
def initial(n):return uid('|'.join([n['id'],str(n['created']),str(n['modified']),'1' if n['deleted'] else '0',n['body'],n['source'],n['type']]))
def validate_note(n):
 if not isinstance(n,dict):raise ValueError('笔记格式不正确')
 extra=n.get('review')
 n={k:n[k] for k in ('id','body','source','type','created','modified','deleted')}
 uuid.UUID(n['id'])
 if not isinstance(n['body'],str) or not n['body'].strip() or len(n['body'].encode('utf-16-le'))//2>200000:raise ValueError('笔记为空或超过20万字符')
 if not isinstance(n['source'],str) or len(n['source'].encode('utf-16-le'))//2>512 or n['type'] not in ('link','excerpt','review'):raise ValueError('来源或类型错误')
 if type(n['deleted']) is not bool or any(type(n[k]) is not int or not 0<=n[k]<=9223372036854775807 for k in ('created','modified')):raise ValueError('笔记时间或状态错误')
 if n['type']=='review':
  from review import validate_review
  n['review']=validate_review(extra)
 elif extra is not None:raise ValueError('原文不能包含整理标记')
 return n
def validate_version(v):
 if not isinstance(v,dict):raise ValueError('版本格式不正确')
 uuid.UUID(v['rev']);parent=v.get('parent')
 if parent is not None:uuid.UUID(parent)
 return dict(rev=v['rev'],parent=parent,note=validate_note(v['note']))
class Store:
 def __init__(self,path):
  self.path=Path(path);self.path.parent.mkdir(parents=True,exist_ok=True);self.lock=threading.RLock()
  self.db=sqlite3.connect(str(self.path),check_same_thread=False);self.db.row_factory=sqlite3.Row
  self.db.execute('PRAGMA journal_mode=WAL')
  self.db.executescript('CREATE TABLE IF NOT EXISTS versions(rev TEXT PRIMARY KEY,note_id TEXT NOT NULL,parent TEXT,data TEXT NOT NULL); CREATE TABLE IF NOT EXISTS notes(id TEXT PRIMARY KEY,body TEXT,source TEXT,type TEXT,created INTEGER,modified INTEGER,deleted INTEGER); CREATE TABLE IF NOT EXISTS mapping(display_id TEXT PRIMARY KEY,logical_id TEXT,rev TEXT); CREATE TABLE IF NOT EXISTS peers(id TEXT PRIMARY KEY,name TEXT,token_hash TEXT);')
  if 'review' not in [r[1] for r in self.db.execute('PRAGMA table_info(notes)')]:self.db.execute('ALTER TABLE notes ADD COLUMN review TEXT')
  self.db.commit()
 def all_versions(self):
  with self.lock:return [dict(rev=r['rev'],parent=r['parent'],note=json.loads(r['data'])) for r in self.db.execute('SELECT * FROM versions ORDER BY rev')]
 def _insert(self,v):self.db.execute('INSERT INTO versions VALUES(?,?,?,?)',(v['rev'],v['note']['id'],v['parent'],json.dumps(v['note'],ensure_ascii=False)))
 def _project(self,logical):
  rows=list(self.db.execute('SELECT * FROM versions WHERE note_id=?',(logical,)));parents={r['parent'] for r in rows if r['parent']};heads=[r for r in rows if r['rev'] not in parents]
  heads.sort(key=lambda r:(json.loads(r['data'])['deleted'],r['rev']))
  self.db.execute('DELETE FROM notes WHERE id IN (SELECT display_id FROM mapping WHERE logical_id=?)',(logical,));self.db.execute('DELETE FROM mapping WHERE logical_id=?',(logical,))
  for i,r in enumerate(heads):
   n=json.loads(r['data']);display=logical if i==0 else uid('shiji-conflict:'+logical+':'+r['rev']);source=n['source'] if i==0 else PREFIX+n['source']
   self.db.execute('INSERT INTO notes VALUES(?,?,?,?,?,?,?,?)',(display,n['body'],source,n['type'],n['created'],n['modified'],int(n['deleted']),json.dumps(n['review'],ensure_ascii=False) if 'review' in n else None))
   self.db.execute('INSERT INTO mapping VALUES(?,?,?)',(display,logical,r['rev']))
 def merge(self,incoming):
  if not isinstance(incoming,list) or len(incoming)>LIMIT:raise ValueError('一次最多同步5000个历史版本')
  incoming=[validate_version(v) for v in incoming]
  with self.lock,self.db:
   existing={v['rev']:v for v in self.all_versions()};union=dict(existing)
   for v in incoming:
    if v['rev'] in union and union[v['rev']]!=v:raise ValueError('同一版本标识对应不同内容')
    union[v['rev']]=v
   if len(union)>LIMIT:raise ValueError('版本超过首版5000个上限，请先导出备份')
   for v in union.values():
    if v['note']['type']=='review':
     for ref in v['note']['review']['sources']:
      src=union.get(ref['rev'])
      if not src or src['note']['id']!=ref['id'] or src['note']['type']!='excerpt':raise ValueError('整理原文历史缺失或类型错误')
   children={r:[] for r in union};roots=[]
   for rev,v in union.items():
    p=v['parent']
    if p:
     if p not in union or union[p]['note']['id']!=v['note']['id']:raise ValueError('版本历史不完整')
     children[p].append(rev)
    else:roots.append(rev)
   visited=0
   while roots:
    rev=roots.pop();visited+=1;roots.extend(children[rev])
   if visited!=len(union):raise ValueError('版本历史存在循环')
   changed=set();added=0
   for rev,v in union.items():
    if rev not in existing:self._insert(v);changed.add(v['note']['id']);added+=1
   for logical in changed:self._project(logical)
   conflicts=self.db.execute('SELECT COUNT(*) FROM mapping WHERE display_id<>logical_id').fetchone()[0]
   return dict(received=added,conflicts=conflicts,total=self.db.execute('SELECT COUNT(*) FROM notes').fetchone()[0])
 def save(self,body,display_id=None,source='电脑记录',deleted=False,base=None):
  if not body.strip():raise ValueError('请输入内容')
  with self.lock:
   old=base or (self.get(display_id) if display_id else None)
   m=self.db.execute('SELECT * FROM mapping WHERE display_id=?',(display_id,)).fetchone() if display_id else None
   now=int(time.time()*1000);logical=old['logical_id'] if old and old.get('logical_id') else m['logical_id'] if m else str(uuid.uuid4());parent=old['rev'] if old and old.get('rev') else m['rev'] if m else None
   if old:source=old['source'];source=source[len(PREFIX):] if source.startswith(PREFIX) else source
   if old and body==old['body'] and bool(deleted)==bool(old['deleted']):return old['id']
   n=dict(id=logical,body=body,source=source,type='link' if __import__('re').fullmatch(r'https?://\S+',body.strip(),__import__('re').I) else 'excerpt',created=old['created'] if old else now,modified=now,deleted=deleted)
   if old and old['type']=='review':
    n['type']='review';n['review']=json.loads(old['review']) if isinstance(old['review'],str) else old['review']
   rev=str(uuid.uuid4());self.merge([dict(rev=rev,parent=parent,note=n)])
   return self.db.execute('SELECT display_id FROM mapping WHERE rev=?',(rev,)).fetchone()[0]
 def get(self,id):
  with self.lock:
   r=self.db.execute('SELECT n.*,m.rev,m.logical_id FROM notes n JOIN mapping m ON n.id=m.display_id WHERE n.id=?',(id,)).fetchone();return dict(r) if r else None
 def list(self,filter='all',query=''):
  with self.lock:
   sql='SELECT n.*,m.rev,m.logical_id FROM notes n JOIN mapping m ON n.id=m.display_id WHERE deleted=?';args=[1 if filter=='trash' else 0]
   if filter in ('link','excerpt','review'):sql+=' AND type=?';args.append(filter)
   if query:sql+=' AND (instr(lower(body),lower(?))>0 OR instr(lower(source),lower(?))>0)';args += [query,query]
   return [dict(r) for r in self.db.execute(sql+' ORDER BY created DESC,n.id',args)]
 def backup(self):
  with self.lock:return dict(format='shiji-backup',version=3,versions=self.all_versions())
 def restore(self,obj):
  if obj.get('format')!='shiji-backup':raise ValueError('不是拾记备份')
  if obj.get('version') in (2,3):return self.merge(obj['versions'])
  if obj.get('version')!=1:raise ValueError('不支持此备份版本')
  notes=[validate_note(n) for n in obj['notes']]
  return self.merge([dict(rev=initial(n),parent=None,note=n) for n in notes])
 def close(self):
  with self.lock:self.db.close()
