import copy,json,tempfile,threading,unittest,uuid,io,urllib.error
from unittest.mock import patch
from pathlib import Path
from store import Store
from review import ReviewEngine,checked,endpoint,complete
import ai_settings

C=dict(base='https://api.siliconflow.cn/v1',model='deepseek-ai/DeepSeek-V4-Flash',key='test-only-not-a-real-key',enabled=True)
class ReviewTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.a=Store(Path(self.tmp.name)/'a.db');self.b=Store(Path(self.tmp.name)/'b.db');self.calls=[]
  def model(c,notes):self.calls.append(copy.deepcopy(notes));return '# 技术学习\n\n- 关键内容 [1]\n\n```python\nprint(1)\n```'
  self.engine=ReviewEngine(self.a,model)
 def tearDown(self):self.a.close();self.b.close();self.tmp.cleanup()
 def test_once_and_original_snapshot(self):
  id=self.a.save('原文\n  保留缩进');old=self.a.get(id);self.engine.run(C,True,'2026-11-28');self.a.save('新记录');self.engine.run(C,True,'2026-11-28');self.engine.run(C,False,'2026-11-28');self.assertEqual(len(self.calls),1);self.assertEqual(self.a.get(id)['body'],old['body']);report=self.a.list('review')[0];self.assertEqual(json.loads(report['review'])['sources'][0]['rev'],old['rev']);self.assertEqual(len(self.engine.pending()),1)
 def test_failure_manual_retry_and_no_auto_retry(self):
  self.a.save('待整理')
  def fail(c,n):raise ValueError('模拟超时')
  self.engine.transport=fail
  with self.assertRaises(ValueError):self.engine.run(C,True,'2026-11-28')
  self.assertEqual(len(self.engine.pending()),1);self.assertEqual(len(self.a.list('review')),0)
  self.engine.transport=lambda c,n:'整理稿';self.engine.run(C,True,'2026-11-28');self.assertEqual(len(self.a.list('review')),0);self.engine.run(C,False,'2026-11-28');self.assertEqual(len(self.a.list('review')),1)
 def test_empty_day_and_next_day(self):
  self.engine.run(C,True,'2026-11-28');self.a.save('稍后添加');self.engine.run(C,True,'2026-11-28');self.assertEqual(len(self.calls),0);self.engine.run(C,True,'2026-11-29');self.assertEqual(len(self.calls),1)
 def test_links_trash_and_reports_excluded(self):
  self.a.save('https://example.com');id=self.a.save('已删除');self.a.save('已删除',id,deleted=True);self.a.save('正文');self.engine.run(C,False,'2026-11-28');self.assertEqual([n['body'] for n in self.calls[0]],['正文']);self.assertEqual(self.engine.pending(),[])
 def test_edited_source_remains_pending(self):
  id=self.a.save('原文')
  def edit_during_request(c,n):self.a.save('请求期间原文有变化',id);return '根据旧原文整理'
  self.engine.transport=edit_during_request;self.engine.run(C,False,'2026-11-28');self.assertEqual(self.engine.pending()[0]['body'],'请求期间原文有变化')
 def test_sync_backup_and_report_edit(self):
  self.a.save('原文');self.engine.run(C,False,'2026-11-28');self.b.merge(self.a.all_versions());other=ReviewEngine(self.b,lambda c,n:self.fail('重复调用'));self.assertEqual(other.pending(),[]);other.run(C,True,'2026-11-28');report=self.b.list('review')[0];self.b.save('人工补充整理稿',report['id'],base=report);self.a.merge(self.b.all_versions());self.assertEqual(self.a.list('review')[0]['body'],'人工补充整理稿');self.assertTrue(json.loads(self.a.list('review')[0]['review'])['sources']);self.b.restore(self.a.backup());self.assertEqual(len(other.pending()),0)
 def test_deleted_report_does_not_repeat_source(self):
  self.a.save('原文');self.engine.run(C,False,'2026-11-28');r=self.a.list('review')[0];self.a.save(r['body'],r['id'],deleted=True);self.assertEqual(self.engine.pending(),[])
 def test_batch_limits_without_truncation(self):
  for i in range(23):self.a.save(str(i)+'a'*4000)
  notes=self.engine.batch();self.assertLessEqual(len(notes),20);self.assertLessEqual(sum(len(n['body']) for n in notes),60000);self.engine.run(C,False,'2026-11-28');self.assertGreater(len(self.engine.pending()),0)
 def test_large_single_note(self):
  self.a.save('大'*100000);self.assertEqual(len(self.engine.batch()[0]['body']),100000)
 def test_invalid_refs_atomic(self):
  self.a.save('原文');self.engine.run(C,False,'2026-11-28');payload=self.a.all_versions();v=next(v for v in payload if v['note']['type']=='review');v['note']['review']['sources'][0]['rev']=str(uuid.uuid4())
  with self.assertRaises(ValueError):self.b.merge(payload)
  self.assertEqual(self.b.list(),[])
 def test_busy_does_not_submit_twice(self):
  self.a.save('原文');start=threading.Event();release=threading.Event()
  def model(c,n):start.set();release.wait(3);return '整理'
  self.engine.transport=model;t=threading.Thread(target=lambda:self.engine.run(C,False,'2026-11-28'));t.start();self.assertTrue(start.wait(2));self.engine.run(C,False,'2026-11-28');release.set();t.join();self.assertEqual(len(self.a.list('review')),1)
 def test_key_encryption_and_endpoint_validation(self):
  ai_settings.save(self.tmp.name,C);self.assertEqual(ai_settings.load(self.tmp.name),C);self.assertNotIn(C['key'].encode(),(Path(self.tmp.name)/'ai-settings.enc').read_bytes())
  for base in ['http://example.com/v1','https://u:pw@example.com/v1','https://example.com/v1?key=x','https://example.com/v1/chat/completions']:
   with self.assertRaises(ValueError):endpoint(base)
  self.assertEqual(endpoint(C['base']),C['base']+'/chat/completions')

class ApiContractTests(unittest.TestCase):
 def response(self,payload):return io.BytesIO(json.dumps(payload).encode('utf-8'))
 def test_siliconflow_request_and_completed_content(self):
  opener=unittest.mock.Mock();opener.open.return_value=self.response(dict(choices=[dict(finish_reason='stop',message=dict(content='# 整理结果'))]))
  with patch('urllib.request.build_opener',return_value=opener):self.assertEqual(complete(C,[dict(body='摘录\n中文')]),'# 整理结果')
  req=opener.open.call_args.args[0];payload=json.loads(req.data);self.assertEqual(req.full_url,C['base']+'/chat/completions');self.assertEqual(req.get_header('Authorization'),'Bearer '+C['key']);self.assertFalse(payload['stream']);self.assertFalse(payload['enable_thinking']);self.assertIn('摘录',payload['messages'][1]['content']);self.assertNotIn(C['key'],payload['messages'][1]['content'])
 def test_incomplete_empty_and_malformed_rejected(self):
  for payload in [dict(choices=[dict(finish_reason='length',message=dict(content='不完整'))]),dict(choices=[dict(message=dict(content=None))]),dict(choices=[]),dict(choices=[dict(message=dict(content=' '))])]:
   opener=unittest.mock.Mock();opener.open.return_value=self.response(payload)
   with patch('urllib.request.build_opener',return_value=opener),self.assertRaises(ValueError):complete(C,[dict(body='原文')])
 def test_error_body_not_exposed(self):
  opener=unittest.mock.Mock();opener.open.side_effect=urllib.error.HTTPError(C['base'],401,'invalid',{},io.BytesIO(('echo '+C['key']).encode()))
  with patch('urllib.request.build_opener',return_value=opener),self.assertRaises(ValueError) as e:complete(C,[dict(body='原文')])
  self.assertNotIn(C['key'],str(e.exception));self.assertIn('密钥',str(e.exception))

if __name__=='__main__':unittest.main(verbosity=2)
