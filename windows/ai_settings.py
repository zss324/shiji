"""DPAPI-protected local credentials. Never included in note backups or synchronization."""
import ctypes,json,os
from ctypes import wintypes
from pathlib import Path
from review import DEFAULT_BASE,DEFAULT_MODEL,checked

class Blob(ctypes.Structure):
 _fields_=[('size',wintypes.DWORD),('data',ctypes.POINTER(ctypes.c_byte))]

def crypt(data,decrypt=False):
 if os.name!='nt':raise ValueError('此版本使用Windows本机账户加密保存密钥')
 buf=ctypes.create_string_buffer(data);src=Blob(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_byte)));out=Blob()
 fn=ctypes.windll.crypt32.CryptUnprotectData if decrypt else ctypes.windll.crypt32.CryptProtectData
 if not fn(ctypes.byref(src),None,None,None,None,1,ctypes.byref(out)):raise ValueError('本机密钥加解密失败，请重新填写')
 try:return ctypes.string_at(out.data,out.size)
 finally:ctypes.windll.kernel32.LocalFree(out.data)

def load(directory):
 path=Path(directory)/'ai-settings.enc'
 if not path.exists():return dict(base=DEFAULT_BASE,model=DEFAULT_MODEL,key='',enabled=False)
 try:return checked(json.loads(crypt(path.read_bytes(),True).decode('utf-8')))
 except Exception:raise ValueError('AI配置无法解密，请在本机重新填写') from None

def save(directory,config):
 config=checked(config);path=Path(directory)/'ai-settings.enc';temp=path.with_suffix('.tmp')
 temp.write_bytes(crypt(json.dumps(config,ensure_ascii=False).encode('utf-8')));temp.replace(path)
