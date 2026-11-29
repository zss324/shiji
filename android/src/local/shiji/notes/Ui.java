package local.shiji.notes;
import android.app.*;import android.content.*;import android.graphics.*;import android.graphics.drawable.*;import android.view.*;import android.widget.*;
final class Ui {
 static final int BG=Color.rgb(246,244,238),PAPER=Color.rgb(255,254,250),INK=Color.rgb(41,39,34),MUTED=Color.rgb(104,99,90),ACCENT=Color.rgb(137,80,13),SOFT=Color.rgb(244,232,206);
 static int dp(Context c,int n){return Math.round(n*c.getResources().getDisplayMetrics().density);}
 static TextView text(Context c,String s,int size,int color){TextView t=new TextView(c);t.setText(s);t.setTextSize(size);t.setTextColor(color);t.setLineSpacing(dp(c,3),1.08f);return t;}
 static TextView heading(Context c,String s,int size){TextView t=text(c,s,size,INK);t.setTypeface(Typeface.DEFAULT,Typeface.BOLD);return t;}
 static GradientDrawable bg(int color,int radius){GradientDrawable g=new GradientDrawable();g.setColor(color);g.setCornerRadius(radius);return g;}
 static Button button(Context c,String s,boolean primary){Button b=new Button(c);b.setText(s);b.setTextSize(15);b.setAllCaps(false);b.setMinHeight(dp(c,48));b.setTextColor(primary?PAPER:ACCENT);b.setBackgroundTintList(android.content.res.ColorStateList.valueOf(primary?INK:SOFT));return b;}
 static LinearLayout column(Context c){LinearLayout l=new LinearLayout(c);l.setOrientation(1);return l;}
 static void gap(LinearLayout l,int n){View v=new View(l.getContext());l.addView(v,new LinearLayout.LayoutParams(1,dp(l.getContext(),n)));}
 static void toast(Context c,String s){Toast.makeText(c,s,Toast.LENGTH_LONG).show();}
 static void screen(Activity a,View root){root.setBackgroundColor(PAPER);root.setOnApplyWindowInsetsListener((v,i)->{v.setPadding(i.getSystemWindowInsetLeft(),i.getSystemWindowInsetTop(),i.getSystemWindowInsetRight(),i.getSystemWindowInsetBottom());return i;});a.setContentView(root);root.requestApplyInsets();}
 static void fail(Activity a,String s){if(a.isFinishing()||a.isDestroyed())return;new AlertDialog.Builder(a).setTitle("未保存").setMessage(s).setPositiveButton("关闭",(d,w)->a.finish()).setOnCancelListener(d->a.finish()).show();}
}
