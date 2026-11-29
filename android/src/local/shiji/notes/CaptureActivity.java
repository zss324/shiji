package local.shiji.notes;
import android.app.*;import android.os.*;import android.content.*;import android.widget.*;
public class CaptureActivity extends Activity {
 boolean tried=false;TextView status;
 public void onCreate(Bundle b){super.onCreate(b);LinearLayout l=Ui.column(this);int p=Ui.dp(this,24);l.setPadding(p,p,p,p);l.addView(Ui.heading(this,"快捷记录",21));Ui.gap(l,10);status=Ui.text(this,"正在读取你刚复制的文字…",15,Ui.MUTED);l.addView(status);Button retry=Ui.button(this,"重试读取",false);l.addView(retry);retry.setOnClickListener(v->read());Button close=Ui.button(this,"返回阅读",false);l.addView(close);close.setOnClickListener(v->finish());setContentView(l);}
 public void onWindowFocusChanged(boolean focus){super.onWindowFocusChanged(focus);if(focus&&!tried){tried=true;new Handler().postDelayed(()->{if(hasWindowFocus()&&!isFinishing())read();},180);}}
 void read(){try{ClipboardManager cm=(ClipboardManager)getSystemService(CLIPBOARD_SERVICE);ClipData clip=cm.getPrimaryClip();if(clip==null||clip.getItemCount()==0||clip.getItemAt(0).getText()==null){status.setText("没有读取到文字。请返回来源应用复制后再试。");return;}String text=Imports.valid(clip.getItemAt(0).getText().toString());if(Db.get(this).duplicate(text)){new AlertDialog.Builder(this).setTitle("这段内容已经记录过").setNegativeButton("返回阅读",(d,w)->finish()).setPositiveButton("再保存一份",(d,w)->commit(text)).show();}else commit(text);}catch(Exception e){status.setText("未保存："+e.getMessage());}}
 void commit(String text){try{Db.get(this).put(new Note(text,"剪贴板快捷记录"));Ui.toast(this,"已记录，继续阅读");finish();}catch(Exception e){status.setText("保存失败，请重试");}}
}
