import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'windows'))
from store import Store
from review import ReviewEngine,DEFAULT_BASE,DEFAULT_MODEL
from sync_server import SyncServer
directory=Path(__file__).parent/'ai-wire-qa';directory.mkdir(exist_ok=True)
s=Store(directory/'qa.db');s.save('电脑自动化模拟原文：TLS指纹检查。',source='隔离QA')
ReviewEngine(s,lambda c,n:'# 电脑自动化模拟整理稿\n- 测试 [1]').run(dict(base=DEFAULT_BASE,model=DEFAULT_MODEL,key='test-only-key'),day='2026-11-28')
server=SyncServer(s,directory,port=42200,host='127.0.0.1')
(directory/'pair.txt').write_text(server.pairing('127.0.0.1'),encoding='utf-8')
try:
 for _ in range(180):
  if len(s.list('review'))==2:
   (directory/'result.txt').write_text('PASS: Python received Android review and original; 2 reports; '+str(len(s.all_versions()))+' versions',encoding='utf-8');time.sleep(5);break
  time.sleep(1)
finally:server.close();s.close()
