import unittest,tempfile,copy,json,uuid,ssl,urllib.request,urllib.error,threading
from pathlib import Path
from store import Store,uid,initial
from sync_server import SyncServer
class SyncTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.a=Store(Path(self.temp.name)/'a.db');self.b=Store(Path(self.temp.name)/'b.db')
 def tearDown(self):self.a.close();self.b.close();self.temp.cleanup()
 def exchange(self):self.a.merge(self.b.all_versions());self.b.merge(self.a.all_versions())
 def test_roundtrip_edits_delete_restore(self):
  id=self.a.save('中文原文\n  保留缩进');self.exchange();self.assertEqual(self.b.get(id)['body'],'中文原文\n  保留缩进');self.b.save('电脑修改',id);self.exchange();self.assertEqual(self.a.get(id)['body'],'电脑修改');self.a.save('电脑修改',id,deleted=True);self.exchange();self.assertEqual(len(self.b.list('trash')),1);self.b.save('电脑修改',id,deleted=False);self.exchange();self.assertEqual(len(self.a.list()),1)
 def test_conflict_and_idempotency(self):
  id=self.a.save('原文');self.exchange();self.a.save('手机修改',id);self.b.save('电脑修改',id);self.exchange();expected={n['id']:n['body'] for n in self.a.list()};self.assertEqual(set(expected.values()),{'手机修改','电脑修改'});self.assertEqual(expected,{n['id']:n['body'] for n in self.b.list()});self.exchange();self.assertEqual(len(self.a.list()),2)
 def test_delete_edit_conflict(self):
  id=self.a.save('原文');self.exchange();self.a.save('原文',id,deleted=True);self.b.save('离线编辑',id);self.exchange();self.assertEqual([n['body'] for n in self.a.list()],['离线编辑']);self.assertEqual(len(self.a.list('trash')),1)
 def test_open_editor_during_sync(self):
  id=self.a.save('原文');self.exchange();old=self.b.get(id);self.a.save('手机新文',id);self.b.merge(self.a.all_versions());self.b.save('旧编辑器的修改',id,base=old);self.exchange();self.assertEqual({n['body'] for n in self.a.list()},{'手机新文','旧编辑器的修改'})
 def test_interruption_after_server_commit(self):
  id=self.a.save('原文');self.exchange();self.a.save('新文',id);self.b.merge(self.a.all_versions());self.b.save('电脑继续修改',id);self.exchange();self.assertEqual(self.a.get(id)['body'],'电脑继续修改');self.assertEqual(len(self.a.list()),1)
 def test_invalid_is_atomic(self):
  id=self.a.save('原文');payload=self.a.all_versions();bad=copy.deepcopy(payload[0]);bad['rev']=str(uuid.uuid4());bad['parent']=str(uuid.uuid4());payload.append(bad)
  with self.assertRaises(ValueError):self.b.merge(payload)
  self.assertEqual(len(self.b.list()),0)
  bad=copy.deepcopy(self.a.all_versions());bad[0]['note']['body']='篡改'
  with self.assertRaises(ValueError):self.a.merge(bad)
  self.assertEqual(self.a.get(id)['body'],'原文')
 def test_backup_and_old_backup(self):
  id=self.a.save('备份');self.b.restore(self.a.backup());self.assertEqual(self.b.get(id)['body'],'备份');self.assertEqual(self.b.restore(self.a.backup())['received'],0);n=dict(id=str(uuid.uuid4()),body='旧笔记',source='旧版本',type='excerpt',created=1,modified=2,deleted=False);obj=dict(format='shiji-backup',version=1,notes=[n]);self.b.restore(obj);self.assertEqual(self.b.restore(obj)['received'],0)
 def test_cycles(self):
  a=str(uuid.uuid4());b=str(uuid.uuid4());n=dict(id=str(uuid.uuid4()),body='a',source='t',type='excerpt',created=1,modified=1,deleted=False)
  with self.assertRaises(ValueError):self.a.merge([dict(rev=a,parent=b,note=n),dict(rev=b,parent=a,note=n)])
 def test_unchanged_save_and_fork_edit(self):
  id=self.a.save('原文');self.a.save('原文',id);self.assertEqual(len(self.a.all_versions()),1);self.exchange();self.a.save('手机改',id);self.b.save('电脑改',id);self.exchange();fork=next(n for n in self.a.list() if n['id']!=id);newid=self.a.save('继续编辑副本',fork['id'],base=fork);self.assertEqual(self.a.get(newid)['body'],'继续编辑副本');self.exchange();self.assertEqual(len(self.b.list()),2)
 def test_https_pair_auth_and_retry(self):
  server=SyncServer(self.a,Path(self.temp.name),port=0,host='127.0.0.1');code=server.pairing('127.0.0.1');params=__import__('urllib.parse',fromlist=['parse_qs']).parse_qs(code.split('?',1)[1]);ctx=ssl.create_default_context(cafile=str(Path(self.temp.name)/'sync-cert.pem'));ctx.check_hostname=False;device=str(uuid.uuid4())
  def call(path,obj,token=''):
   req=urllib.request.Request('https://127.0.0.1:'+str(server.port)+path,data=json.dumps(obj).encode(),headers={'Authorization':'Bearer '+token,'X-Shiji-Device':device},method='POST');return json.load(urllib.request.urlopen(req,context=ctx))
  try:
   with self.assertRaises(urllib.error.HTTPError):call('/sync',dict(protocol=2,versions=[]))
   token=call('/pair',dict(code=params['code'][0],device_id=device,name='测试手机'))['token']
   with self.assertRaises(urllib.error.HTTPError):call('/pair',dict(code=params['code'][0],device_id=device))
   self.b.save('HTTPS传输中文');payload=dict(protocol=2,versions=self.b.all_versions());self.assertEqual(call('/sync',payload,token)['stats']['received'],1);self.assertEqual(call('/sync',payload,token)['stats']['received'],0);self.assertTrue(call('/ack',dict(received=1),token)['ok']);server.revoke()
   with self.assertRaises(urllib.error.HTTPError):call('/sync',payload,token)
  finally:server.close()
if __name__=='__main__':unittest.main(verbosity=2)
