package local.shiji.notes;
import android.text.*;import android.text.style.*;import android.graphics.Typeface;
final class Markdown {
 // Native text only: no HTML, script, network images or automatic link opening.
 static CharSequence display(String text){SpannableStringBuilder out=new SpannableStringBuilder();boolean code=false;for(String line:text.split("\n",-1)){if(line.startsWith("```")){code=!code;continue;}boolean heading=!code&&line.matches("#{1,6} .*"),bullet=!code&&(line.startsWith("- ")||line.startsWith("* "));String visible=heading?line.replaceFirst("^#{1,6} +",""):bullet?"• "+line.substring(2):line;int start=out.length();out.append(visible).append('\n');int end=out.length();if(heading){out.setSpan(new StyleSpan(Typeface.BOLD),start,end,33);out.setSpan(new RelativeSizeSpan(1.18f),start,end,33);}if(code){out.setSpan(new TypefaceSpan("monospace"),start,end,33);out.setSpan(new BackgroundColorSpan(0xfff0ede5),start,end,33);}if(bullet)out.setSpan(new LeadingMarginSpan.Standard(12,24),start,end,33);}return out;}
}
