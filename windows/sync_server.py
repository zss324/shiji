import base64,datetime,hashlib,hmac,ipaddress,json,secrets,socket,ssl,threading,time,urllib.parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import rsa
MAX_BYTES=20*1024*1024
def addresses():
 found=set()
 for item in socket.getaddrinfo(socket.gethostname(),None,socket.AF_INET):
  ip=item[4][0]
  if ipaddress.ip_address(ip).is_private and not ip.startswith('127.'):found.add(ip)
 preferred=None
 try:
  with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as route:route.connect(('192.0.2.1',9));preferred=route.getsockname()[0]
 except OSError:pass
 return sorted(found,key=lambda ip:(ip!=preferred,ip)) or ['127.0.0.1']
def certificate(directory):
 keypath=directory/'sync-key.pem';certpath=directory/'sync-cert.pem'
 if not keypath.exists() or not certpath.exists():
  key=rsa.generate_private_key(public_exponent=65537,key_size=2048);now=datetime.datetime.now(datetime.timezone.utc);name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Shiji local device')])
  cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=3650)).add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True).sign(key,hashes.SHA256())
  keypath.write_bytes(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()));certpath.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
 cert=x509.load_pem_x509_certificate(certpath.read_bytes());return keypath,certpath,cert.fingerprint(hashes.SHA256()).hex()
class SyncServer:
 def __init__(self,store,directory,port=42198,host='0.0.0.0',changed=lambda s:None):
  self.store=store;self.directory=Path(directory);self.changed=changed;self.guard=threading.Lock();self.code=None;self.deadline=0;self.attempts=0
  key,cert,self.pin=certificate(self.directory);owner=self
  class Handler(BaseHTTPRequestHandler):
   def log_message(self,*args):pass
   def setup(self):super().setup();self.connection.settimeout(20)
   def do_POST(self):
    try:
     size=int(self.headers.get('Content-Length','-1'))
     if not 0<size<=MAX_BYTES:raise ValueError('请求大小不受支持')
     raw=self.rfile.read(size)
     if len(raw)!=size:raise ValueError('传输中断，未应用此次数据')
     obj=json.loads(raw)
     if self.path=='/pair':
      with owner.guard:
       owner.attempts+=1
       if not owner.code or time.monotonic()>owner.deadline or owner.attempts>8 or not hmac.compare_digest(str(obj.get('code','')),owner.code):self.reply(403,dict(error='配对码失效，请在电脑重新生成'));return
       import uuid;uuid.UUID(obj['device_id']);name=str(obj.get('name','Android'))[:80];token=secrets.token_urlsafe(32)
       with owner.store.lock,owner.store.db:owner.store.db.execute('INSERT OR REPLACE INTO peers VALUES(?,?,?)',(obj['device_id'],name,hashlib.sha256(token.encode()).hexdigest()))
       owner.code=None
      owner.changed('已配对：'+name);self.reply(200,dict(token=token,name=socket.gethostname(),protocol=2));return
     if self.path not in ('/sync','/ack'):self.reply(404,dict(error='不存在此入口'));return
     token=self.headers.get('Authorization','').removeprefix('Bearer ')
     with owner.store.lock:peer=owner.store.db.execute('SELECT token_hash FROM peers WHERE id=?',(self.headers.get('X-Shiji-Device',''),)).fetchone()
     if not peer or not hmac.compare_digest(peer[0],hashlib.sha256(token.encode()).hexdigest()):self.reply(401,dict(error='设备未配对或已撤销'));return
     if self.path=='/ack':owner.changed('同步完成 · 手机收到 '+str(int(obj.get('received',0)))+' 个新版本');self.reply(200,dict(ok=True));return
     if obj.get('protocol')!=2:raise ValueError('请将手机和电脑都升级到0.3.0再同步')
     stats=owner.store.merge(obj['versions']);payload=dict(protocol=2,versions=owner.store.all_versions(),stats=stats)
     data=json.dumps(payload,ensure_ascii=False).encode('utf-8')
     if len(data)>MAX_BYTES:raise ValueError('总版本数据超过首版20MB上限')
     owner.changed('电脑已接收 %s 个新版本；等待手机接收完成'%stats['received']);self.reply(200,payload)
    except (BrokenPipeError,ConnectionResetError,socket.timeout):pass
    except Exception as e:
     try:self.reply(400,dict(error=str(e)[:180]))
     except Exception:pass
   def reply(self,status,obj):
    b=json.dumps(obj,ensure_ascii=False).encode('utf-8');self.send_response(status);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(b)));self.send_header('Connection','close');self.end_headers();self.wfile.write(b);self.close_connection=True
  self.http=ThreadingHTTPServer((host,port),Handler);self.http.daemon_threads=True
  ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(str(cert),str(key));self.http.socket=ctx.wrap_socket(self.http.socket,server_side=True);self.port=self.http.server_address[1]
  self.thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.thread.start()
 def pairing(self,host):
  with self.guard:self.code=secrets.token_urlsafe(18);self.deadline=time.monotonic()+300;self.attempts=0;return 'shiji://pair?'+urllib.parse.urlencode(dict(host=host,port=self.port,pin=self.pin,code=self.code))
 def revoke(self):
  with self.guard:self.code=None
  with self.store.lock,self.store.db:self.store.db.execute('DELETE FROM peers')
 def close(self):self.http.shutdown();self.http.server_close()
