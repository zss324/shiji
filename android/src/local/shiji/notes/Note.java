package local.shiji.notes;
import org.json.*;import java.util.*;
final class Note {
 String id,body,source,type,baseRev,logicalId;long created,modified;boolean deleted;JSONObject review;
 Note(String body,String source){this.id=UUID.randomUUID().toString();this.body=body;this.source=source;this.type=body.trim().matches("(?is)https?://\\S+")?"link":"excerpt";created=modified=System.currentTimeMillis();}
 String title(){String s=body.trim().split("\\n",2)[0];return s.length()>34?s.substring(0,34)+"…":s;}
 JSONObject json()throws JSONException{JSONObject j=new JSONObject().put("id",id).put("body",body).put("source",source).put("type",type).put("created",created).put("modified",modified).put("deleted",deleted);if(review!=null)j.put("review",review);return j;}
 static Note from(JSONObject j)throws Exception{String b=j.getString("body");if(b.trim().isEmpty()||b.length()>200000)throw new Exception("笔记内容为空或超过20万字符");Note n=new Note(b,j.getString("source"));n.id=j.getString("id");UUID.fromString(n.id);n.type=j.getString("type");if(!n.type.equals("link")&&!n.type.equals("excerpt")&&!n.type.equals("review"))throw new Exception("笔记类型错误");if(n.type.equals("review"))n.review=ReviewData.validate(j.getJSONObject("review"));else if(j.has("review"))throw new Exception("原文不能包含整理标记");n.created=j.getLong("created");n.modified=j.getLong("modified");n.deleted=j.getBoolean("deleted");if(n.source.length()>512||n.created<0||n.modified<0)throw new Exception("笔记数据错误");return n;}
}
