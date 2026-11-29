import ctypes,json,os,queue,sys,threading,time,tkinter as tk
from pathlib import Path
from tkinter import ttk,messagebox,filedialog
import qrcode
from PIL import ImageTk
from store import Store
from review import ReviewEngine
import ai_settings
from sync_server import SyncServer,addresses
BG='#f6f4ee';PAPER='#fffefa';INK='#292722';MUTED='#68635a';ACCENT='#89500d';SOFT='#f4e8ce'
DATA=Path(os.environ.get('SHIJI_DATA_DIR',r'D:\Codex\data\shiji-desktop'))
class App:
 def __init__(self):
  self.root=tk.Tk();self.root.title('拾记 · 电脑端');self.root.geometry('1120x800');self.root.minsize(800,580);self.root.configure(bg=BG)
  self.store=Store(DATA/'shiji.db');self.review_engine=ReviewEngine(self.store);self.ai_busy=False;self.shutting_down=False;self.auto_day=None;self.events=queue.Queue();self.server=None;self.selected=None;self.dirty=False;self.loading=False;self.filter='all';self.current=None
  style=ttk.Style();style.theme_use('clam');style.configure('.',font=('Microsoft YaHei UI',11));style.configure('TFrame',background=PAPER);style.configure('TLabel',background=PAPER,foreground=INK);style.configure('Muted.TLabel',foreground=MUTED);style.configure('TButton',padding=(14,10),background=SOFT,foreground=ACCENT,borderwidth=0);style.map('TButton',background=[('active','#e9d9b9')]);style.configure('Primary.TButton',background=INK,foreground=PAPER);style.map('Primary.TButton',background=[('active','#4a4234')]);style.configure('Treeview',rowheight=64,background=PAPER,fieldbackground=PAPER,foreground=INK,borderwidth=0);style.map('Treeview',background=[('selected',SOFT)],foreground=[('selected',INK)]);style.configure('Treeview.Heading',background=BG,padding=10)
  outer=ttk.Frame(self.root,padding=24);outer.pack(fill='both',expand=True,padx=20,pady=20)
  top=ttk.Frame(outer);top.pack(fill='x');ttk.Label(top,text='拾记',font=('Microsoft YaHei UI',24,'bold')).pack(side='left');ttk.Label(top,text='  把有用的留下',style='Muted.TLabel').pack(side='left',padx=16)
  ttk.Button(top,text='设备同步',command=self.sync_window).pack(side='right');ttk.Button(top,text='备份',command=self.backups).pack(side='right',padx=10);ttk.Button(top,text='AI 设置',command=self.ai_window).pack(side='right')
  toolbar=ttk.Frame(outer);toolbar.pack(fill='x',pady=(24,16));ttk.Button(toolbar,text='＋ 记一条',style='Primary.TButton',command=self.new).pack(side='left');ttk.Button(toolbar,text='记录剪贴板',command=self.clipboard).pack(side='left',padx=10)
  self.search=tk.StringVar();entry=ttk.Entry(toolbar,textvariable=self.search,font=('Microsoft YaHei UI',12));entry.pack(side='right',fill='x',expand=True,padx=(24,0));ttk.Label(toolbar,text='搜索',style='Muted.TLabel').pack(side='right');self.search.trace_add('write',lambda *a:self.refresh())
  filters=ttk.Frame(outer);filters.pack(fill='x',pady=(0,12));self.filter_buttons={}
  for val,label in [('all','全部'),('excerpt','摘录'),('link','稍后阅读'),('review','整理稿'),('trash','回收站')]:
   b=ttk.Button(filters,text=label,command=lambda v=val:self.set_filter(v));b.pack(side='left',padx=(0,8));self.filter_buttons[val]=b
  panes=ttk.Panedwindow(outer,orient='horizontal');panes.pack(fill='both',expand=True);left=ttk.Frame(panes);right=ttk.Frame(panes,padding=(24,0,0,0));panes.add(left,weight=2);panes.add(right,weight=3)
  self.tree=ttk.Treeview(left,columns=('source',),show='tree',selectmode='browse',height=6);self.tree.column('#0',width=350,stretch=True);ys=ttk.Scrollbar(left,orient='vertical',command=self.tree.yview);self.tree.configure(yscrollcommand=ys.set);ys.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True);self.tree.bind('<<TreeviewSelect>>',self.choose)
  self.meta=ttk.Label(right,text='选一条记录，或开始写下想法。',style='Muted.TLabel',wraplength=500);self.meta.pack(anchor='w',pady=(0,12))
  self.editor=tk.Text(right,height=10,wrap='word',font=('Microsoft YaHei UI',13),bg=PAPER,fg=INK,insertbackground=INK,relief='flat',highlightthickness=1,highlightbackground='#e3dfd5',highlightcolor=ACCENT,padx=14,pady=14,undo=True);self.editor.pack(fill='both',expand=True);self.editor.bind('<<Modified>>',self.modified);self.editor.tag_configure('heading',font=('Microsoft YaHei UI',17,'bold'),spacing1=12,spacing3=8);self.editor.tag_configure('code',font=('Consolas',12),background='#f0ede5');self.editor.tag_configure('bullet',lmargin1=12,lmargin2=24,spacing3=6)
  actions=ttk.Frame(right);actions.pack(fill='x',pady=(12,0));ttk.Button(actions,text='保存  Ctrl+S',style='Primary.TButton',command=self.save).pack(side='right');self.trash_button=ttk.Button(actions,text='移入回收站',command=self.trash);self.trash_button.pack(side='left');ttk.Button(actions,text='来源',command=self.open_link).pack(side='left',padx=8)
  reviewbar=ttk.Frame(outer);reviewbar.pack(fill='x',pady=(10,0));ttk.Button(reviewbar,text='整理待处理摘录 / 重试',command=self.start_review).pack(side='left');self.ai_hint=tk.StringVar(value='AI整理稿单独保存，原文保留');ttk.Label(reviewbar,textvariable=self.ai_hint,style='Muted.TLabel').pack(side='left',padx=12)
  self.status=tk.StringVar(value='本地保存 · 数据位于 '+str(DATA));ttk.Label(outer,textvariable=self.status,style='Muted.TLabel',wraplength=1000).pack(anchor='w',pady=(16,0))
  self.root.bind('<Control-s>',lambda e:self.save());self.root.bind('<Control-n>',lambda e:self.new());self.root.protocol('WM_DELETE_WINDOW',self.close);self.root.after(200,self.poll);self.refresh();self.hotkey();self.root.after(700,self.auto_review);self.root.bind('<FocusIn>',lambda e:self.auto_review() if e.widget is self.root else None)
 def modified(self,e=None):
  if self.editor.edit_modified():
   if not self.loading:self.dirty=True
   self.editor.edit_modified(False)
 def body(self):return self.editor.get('1.0','end-1c')
 def load(self,n):
  self.loading=True;self.current=n;self.selected=n['id'] if n else None;self.editor.delete('1.0','end');self.editor.insert('1.0',n['body'] if n else '');self.editor.edit_modified(False);self.loading=False;self.dirty=False;self.format_review()
  self.meta.configure(text=(n['source']+' · '+time.strftime('%Y-%m-%d %H:%M',time.localtime(n['created']/1000))+(' · 仅保存链接' if n['type']=='link' else '')) if n else '新笔记 · 标题会使用首行预览')
  self.trash_button.configure(text='恢复记录' if n and n['deleted'] else '移入回收站')
 def discard(self):return not self.dirty or messagebox.askyesno('尚未保存','放弃当前未保存的修改？',parent=self.root)
 def refresh(self):
  rows=self.store.list(self.filter,self.search.get());old=self.selected;self.tree.delete(*self.tree.get_children())
  for n in rows:self.tree.insert('','end',iid=n['id'],text=('  '+n['body'].strip().split('\n')[0][:48]),values=(n['source'],))
  if old and self.tree.exists(old):self.tree.selection_set(old)
  if old and not self.dirty:self.load(self.store.get(old))
  for v,b in self.filter_buttons.items():b.configure(style='Primary.TButton' if v==self.filter else 'TButton')
 def choose(self,e=None):
  ids=self.tree.selection()
  if not ids:return
  if ids[0]==self.selected:return
  if not self.discard():
   if self.selected and self.tree.exists(self.selected):self.tree.selection_set(self.selected)
   return
  self.load(self.store.get(ids[0]))
 def set_filter(self,v):
  if not self.discard():return
  self.filter=v;self.selected=None;self.load(None);self.refresh()
 def new(self):
  if self.discard():self.tree.selection_remove(self.tree.selection());self.load(None);self.editor.focus_set()
 def save(self):
  try:
   body=self.body();id=self.store.save(body,self.selected,base=self.current);self.dirty=False;self.refresh();n=self.store.get(id);self.load(n);self.status.set('已保存在本机')
  except Exception as e:messagebox.showerror('未保存',str(e),parent=self.root)
 def trash(self):
  if not self.current:return
  if not self.discard():return
  n=self.current
  try:self.store.save(n['body'],n['id'],deleted=not n['deleted'],base=n);self.load(None);self.refresh();self.status.set('已恢复' if n['deleted'] else '已移入回收站，可恢复')
  except Exception as e:messagebox.showerror('未完成',str(e),parent=self.root)
 def clipboard(self,background=False):
  try:
   text=self.root.clipboard_get()
   if not text.strip():raise ValueError('剪贴板没有文字')
   if any(n['body']==text for n in self.store.list()):self.status.set('这段内容已经记录过');return
   self.store.save(text,source='电脑剪贴板快捷记录');self.refresh();self.status.set('已记录剪贴板文字，继续阅读')
  except Exception as e:self.status.set('未记录：'+str(e))
 def open_link(self):
  if self.current and self.current['type']=='review':self.review_sources();return
  if self.current and self.current['type']=='link':__import__('webbrowser').open(self.current['body'].strip())
  else:self.status.set('当前记录没有可打开的原链接')
 def format_review(self):
  for tag in ('heading','code','bullet'):self.editor.tag_remove(tag,'1.0','end')
  if not self.current or self.current['type']!='review':return
  code=False
  for i,line in enumerate(self.body().splitlines(),1):
   if line.startswith('```'):code=not code;self.editor.tag_add('code',f'{i}.0',f'{i}.end');continue
   tag='code' if code else 'heading' if line.startswith('#') else 'bullet' if line.startswith(('- ','* ')) else None
   if tag:self.editor.tag_add(tag,f'{i}.0',f'{i}.end')
 def review_sources(self):
  meta=json.loads(self.current['review']);versions={v['rev']:v['note'] for v in self.store.all_versions()};win=tk.Toplevel(self.root);win.title('整理所用原文 · 历史快照');win.geometry('750x620');box=tk.Text(win,wrap='word',font=('Microsoft YaHei UI',12),padx=20,pady=20);box.pack(fill='both',expand=True)
  for i,ref in enumerate(meta['sources'],1):
   n=versions.get(ref['rev']);box.insert('end',f'[{i}]\n'+(n['body']+'\n来源：'+n['source'] if n else '原文版本暂未同步')+'\n\n')
  box.configure(state='disabled')
 def auto_review(self):
  try:
   c=ai_settings.load(DATA)
   from review import today
   day=today()
   if c.get('enabled') and self.auto_day!=day and not self.ai_busy:self.auto_day=day;self.start_review(True)
  except Exception as e:self.ai_hint.set(str(e))
 def start_review(self,automatic=False):
  if self.ai_busy:self.ai_hint.set('正在整理，请稍候');return
  try:
   c=ai_settings.load(DATA)
   from review import checked
   c=checked(c)
  except Exception as e:
   self.ai_hint.set(str(e))
   if not automatic:self.ai_window()
   return
  self.ai_busy=True;self.ai_hint.set('正在整理…可以继续记录，完成后原文仍保留')
  def work():
   try:msg=self.review_engine.run(c,automatic)
   except Exception as e:msg='未完成：'+str(e)
   self.events.put(('ai',msg))
  threading.Thread(target=work,daemon=True).start()
 def ai_window(self):
  if hasattr(self,'aiwin') and self.aiwin.winfo_exists():self.aiwin.lift();return
  try:c=ai_settings.load(DATA)
  except Exception:
   from review import DEFAULT_BASE,DEFAULT_MODEL
   c=dict(base=DEFAULT_BASE,model=DEFAULT_MODEL,key='',enabled=False)
  self.aiwin=win=tk.Toplevel(self.root);win.title('AI 整理设置');win.geometry('660x630');win.minsize(580,600);f=ttk.Frame(win,padding=24);f.pack(fill='both',expand=True)
  ttk.Label(f,text='把摘录整理成学习笔记',font=('Microsoft YaHei UI',18,'bold')).pack(anchor='w');ttk.Label(f,text='将待整理摘录的正文发送到你填写的服务商。密钥仅在本机加密保存，不随笔记同步。',wraplength=590,style='Muted.TLabel').pack(anchor='w',pady=(10,16))
  fields={}
  for key,label in [('base','接口地址 Base URL'),('model','模型名'),('key','API 密钥')]:
   ttk.Label(f,text=label).pack(anchor='w');v=tk.StringVar(value=c[key]);fields[key]=v;ttk.Entry(f,textvariable=v,show='•' if key=='key' else '',font=('Microsoft YaHei UI',11)).pack(fill='x',pady=(4,12))
  enabled=tk.BooleanVar(value=c['enabled']);ttk.Checkbutton(f,text='本机每天首次打开时自动整理',variable=enabled).pack(anchor='w',pady=8)
  ttk.Label(f,text='每天自动检查一次；失败不循环重试，可手动重试。每批最多20条，余下明天处理。链接和已有整理稿跳过。建议只在一端开启自动整理，结果可同步。',wraplength=590,style='Muted.TLabel').pack(anchor='w',pady=8)
  hint=tk.StringVar(value='保存后返回首页，若开启自动整理，会检查今天是否需要整理。');ttk.Label(f,textvariable=hint,wraplength=590).pack(anchor='w',pady=8)
  def save():
   try:ai_settings.save(DATA,dict(**{k:v.get() for k,v in fields.items()},enabled=enabled.get()));hint.set('设置已保存。可返回首页点击“整理待处理摘录 / 重试”。')
   except Exception as e:hint.set(str(e))
  ttk.Button(f,text='保存配置',style='Primary.TButton',command=save).pack(anchor='w',pady=8)
 def backups(self):
  win=tk.Toplevel(self.root);win.title('本地备份');win.geometry('440x230');f=ttk.Frame(win,padding=24);f.pack(fill='both',expand=True)
  ttk.Label(f,text='包含原文、回收站和同步历史。').pack(anchor='w',pady=(0,16))
  def export():
   path=filedialog.asksaveasfilename(parent=win,defaultextension='.json',initialfile='拾记电脑备份.json',initialdir=str(DATA))
   if path:
    try:Path(path).write_text(json.dumps(self.store.backup(),ensure_ascii=False,indent=2),encoding='utf-8');self.status.set('备份已保存：'+path)
    except Exception as e:messagebox.showerror('导出失败',str(e),parent=win)
  def restore():
   path=filedialog.askopenfilename(parent=win,filetypes=[('拾记JSON备份','*.json')],initialdir=str(DATA))
   if path:
    try:
     if Path(path).stat().st_size>20*1024*1024:raise ValueError('文件超过20MB')
     stats=self.store.restore(json.loads(Path(path).read_text('utf-8')));self.refresh();self.status.set('合并完成：收到 %s 个新版本'%stats['received'])
    except Exception as e:messagebox.showerror('导入失败',str(e),parent=win)
  ttk.Button(f,text='导出备份',command=export).pack(fill='x',pady=4);ttk.Button(f,text='合并导入备份',command=restore).pack(fill='x',pady=4)
 def sync_window(self):
  if hasattr(self,'syncwin') and self.syncwin.winfo_exists():self.syncwin.lift();return
  self.syncwin=win=tk.Toplevel(self.root);win.title('手机与电脑同步');win.geometry('670x780');win.minsize(620,700);box=ttk.Frame(win);box.pack(fill='both',expand=True);canvas=tk.Canvas(box,bg=PAPER,highlightthickness=0);bar=ttk.Scrollbar(box,orient='vertical',command=canvas.yview);canvas.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');canvas.pack(side='left',fill='both',expand=True);f=ttk.Frame(canvas,padding=24);item=canvas.create_window((0,0),window=f,anchor='nw');f.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')));canvas.bind('<Configure>',lambda e:canvas.itemconfigure(item,width=e.width))
  ttk.Label(f,text='回家，让记录汇合',font=('Microsoft YaHei UI',20,'bold')).pack(anchor='w');ttk.Label(f,text='双方连接同一网络。电脑开启同步，手机扫码配对。',style='Muted.TLabel').pack(anchor='w',pady=(8,16))
  hosts=addresses();self.host=tk.StringVar(value=hosts[0]);ttk.Label(f,text='电脑局域网地址（选与手机同网的地址）').pack(anchor='w');ttk.Combobox(f,textvariable=self.host,values=hosts,state='readonly').pack(fill='x',pady=8)
  self.qr_label=ttk.Label(f,text='点击“开启同步并生成配对码”');self.qr_label.pack(pady=8);self.pairtext=tk.Text(f,height=4,wrap='char',font=('Consolas',10));self.pairtext.pack(fill='x',pady=8)
  self.sync_status=tk.StringVar(value='尚未开启同步');ttk.Label(f,textvariable=self.sync_status,style='Muted.TLabel',wraplength=600).pack(anchor='w',pady=8)
  def start():
   try:
    if self.server is None:self.server=SyncServer(self.store,DATA,changed=lambda s:self.events.put(('sync',s)))
    text=self.server.pairing(self.host.get());self.pairtext.delete('1.0','end');self.pairtext.insert('1.0',text);self.qr=ImageTk.PhotoImage(qrcode.make(text).resize((260,260)));self.qr_label.configure(image=self.qr,text='');self.sync_status.set('同步已开启 · 配对码5分钟有效、仅使用一次。已配对手机可直接点一键同步。')
   except Exception as e:messagebox.showerror('无法开启同步',str(e),parent=win)
  buttons=ttk.Frame(f);buttons.pack(fill='x',pady=8);ttk.Button(buttons,text='开启同步 / 刷新配对码',style='Primary.TButton',command=start).pack(side='left')
  def stop():
   if self.server:self.server.close();self.server=None
   self.qr_label.configure(image='',text='同步已停止');self.pairtext.delete('1.0','end');self.sync_status.set('同步已停止，笔记仍保存在本机')
  ttk.Button(buttons,text='停止同步',command=stop).pack(side='left',padx=8)
  def revoke():
   if messagebox.askyesno('撤销配对','撤销全部手机的同步权限？笔记仍保留。',parent=win):
    if self.server:self.server.revoke()
    else:
     with self.store.lock,self.store.db:self.store.db.execute('DELETE FROM peers')
    self.sync_status.set('已撤销全部设备，请重新生成配对码')
  ttk.Button(f,text='撤销已配对设备',command=revoke).pack(anchor='w',pady=8);ttk.Label(f,text='若手机连不上：检查电脑防火墙的专用网络权限、访客Wi-Fi隔离。\n只有开启同步时监听局域网；关闭电脑程序会停止同步。',style='Muted.TLabel',wraplength=600).pack(anchor='w',pady=8)
 def poll(self):
  try:
   while True:
    kind,msg=self.events.get_nowait()
    if kind=='ai':
     self.ai_busy=False;self.ai_hint.set(msg);self.status.set(msg);self.refresh()
    elif kind=='clipboard':self.clipboard(True)
    else:
     self.status.set(msg)
     if hasattr(self,'sync_status'):self.sync_status.set(msg)
     self.refresh()
  except queue.Empty:pass
  self.root.after(200,self.poll)
 def hotkey(self):
  if sys.platform!='win32':return
  def work():
   from ctypes import wintypes
   user=ctypes.windll.user32
   if not user.RegisterHotKey(None,1,0x0002|0x0001|0x4000,ord('N')):self.events.put(('info','全局 Ctrl+Alt+N 已被占用，可用首页“记录剪贴板”'));return
   self.hotkey_thread=ctypes.windll.kernel32.GetCurrentThreadId();msg=wintypes.MSG()
   try:
    while user.GetMessageW(ctypes.byref(msg),None,0,0)>0:
     if msg.message==0x0312:self.events.put(('clipboard',None))
   finally:user.UnregisterHotKey(None,1)
  threading.Thread(target=work,daemon=True).start();self.status.set('已就绪 · 复制后按 Ctrl+Alt+N 快捷记录；Ctrl+S 保存、Ctrl+N 新建')
 def close(self):
  if not self.discard():return
  if self.server:self.server.close()
  if getattr(self,'hotkey_thread',None):ctypes.windll.user32.PostThreadMessageW(self.hotkey_thread,0x0012,0,0)
  self.shutting_down=True;self.store.close();self.root.destroy()
if __name__=='__main__':
 try:App().root.mainloop()
 except Exception as e:messagebox.showerror('拾记无法启动',str(e))
