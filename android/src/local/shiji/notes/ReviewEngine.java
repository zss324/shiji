package local.shiji.notes;
import android.content.*;import android.os.*;import org.json.*;import java.util.*;
final class ReviewEngine {
 interface Transport {String complete(JSONObject config,List<Note> notes)throws Exception;}
 static volatile boolean busy=false;static volatile String status="整理稿单独保存，原文保留。";
 static String execute(Db db,JSONObject config,boolean auto,String day,Transport transport)throws Exception{config=AiSettings.checked(config);if(!ReviewData.claim(db,day,auto))return "今天已检查过；新的摘录将在下次整理。";List<Note> notes=ReviewData.batch(db);if(notes.isEmpty())return "没有待整理的文字摘录；链接记录会跳过。";String text=transport.complete(config,notes);ReviewData.finish(db,day,notes,text,config.getString("model"));return "整理完成："+notes.size()+" 条原文，已单独保存；剩余 "+ReviewData.pending(db).size()+" 条待整理。";}
 static synchronized void start(Context context,boolean auto,Runnable done){if(busy)return;Context c=context.getApplicationContext();JSONObject config;try{config=AiSettings.load(c);if(auto&&!config.optBoolean("enabled"))return;AiSettings.checked(config);}catch(Exception e){if(!auto){status=e.getMessage();done.run();}return;}busy=true;status="正在整理…可以继续记录，原文仍保留。";new Thread(()->{try{status=execute(Db.get(c),config,auto,ReviewData.today(),AiClient::complete);}catch(Exception e){status="未完成："+e.getMessage();}finally{busy=false;new Handler(Looper.getMainLooper()).post(done);}},"daily-review").start();}
}
