package com.nonarpbl3.notes

import android.app.*
import android.os.Bundle
import android.graphics.Color
import android.graphics.Typeface
import android.view.Gravity
import android.view.View
import android.widget.*
import android.text.*
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.text.SimpleDateFormat
import java.util.*

class MainActivity : Activity() {
 companion object { init { System.loadLibrary("rustnotes") } }
 private external fun nativeLoadNotes(path:String):String
 private external fun nativeSaveNotes(path:String,data:String):Boolean
 private external fun nativeSearchNotes(data:String,query:String):String
 private val path by lazy { File(filesDir,"notes.json").absolutePath }
 private val notes= mutableListOf<JSONObject>()
 private lateinit var list:LinearLayout
 private lateinit var search:EditText
 private lateinit var count:TextView
 private val ink=Color.rgb(25,36,52)
 private val muted=Color.rgb(112,126,144)
 private val blue=Color.rgb(49,112,220)
 private val bg=Color.rgb(246,248,252)

 override fun onCreate(saved:Bundle?){super.onCreate(saved)
  window.statusBarColor=bg;window.navigationBarColor=bg
  window.decorView.systemUiVisibility=View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR or View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR
  val root=LinearLayout(this).apply{orientation=1;setPadding(dp(20),dp(26),dp(20),dp(14));setBackgroundColor(bg)}
  root.addView(TextView(this).apply{text="Заметки";textSize=30f;setTextColor(ink);typeface=Typeface.DEFAULT_BOLD})
  root.addView(TextView(this).apply{text="Локально. Быстро. На Rust.";textSize=13f;setTextColor(muted);setPadding(0,dp(4),0,dp(16))})
  search=EditText(this).apply{hint="Поиск по заметкам";setSingleLine(true);textSize=15f;setPadding(dp(14),0,dp(14),0);background=shape(Color.WHITE,dp(13))}
  root.addView(search,LinearLayout.LayoutParams(-1,dp(48)))
  search.addTextChangedListener(object:TextWatcher{override fun beforeTextChanged(s:CharSequence?,st:Int,c:Int,a:Int){};override fun onTextChanged(s:CharSequence?,st:Int,b:Int,c:Int){render()};override fun afterTextChanged(s:Editable?) {}})
  count=TextView(this).apply{setTextColor(muted);textSize=12f;setPadding(dp(2),dp(14),0,dp(8))}
  root.addView(count)
  val scroll=ScrollView(this);list=LinearLayout(this).apply{orientation=1};scroll.addView(list)
  root.addView(scroll,LinearLayout.LayoutParams(-1,0,1f))
  root.addView(Button(this).apply{text="+  Новая заметка";isAllCaps=false;textSize=15f;setTextColor(Color.WHITE);background=shape(blue,dp(15));setOnClickListener{edit(null)}},LinearLayout.LayoutParams(-1,dp(54)).apply{topMargin=dp(10)})
  setContentView(root);load()
 }
 private fun load(){try{val a=JSONArray(nativeLoadNotes(path));notes.clear();for(i in 0 until a.length())notes.add(a.getJSONObject(i));render()}catch(e:Throwable){error("Не удалось открыть заметки: "+e.message)}}
 private fun save(){val a=JSONArray();notes.forEach{a.put(it)};try{nativeSaveNotes(path,a.toString())}catch(e:Throwable){error("Ошибка сохранения: "+e.message)}}
 private fun render(){if(!::list.isInitialized)return;list.removeAllViews()
  val raw=JSONArray();notes.forEach{raw.put(it)}
  val a=JSONArray(nativeSearchNotes(raw.toString(),search.text.toString()))
  val visible=(0 until a.length()).map{a.getJSONObject(it)}.filter{!it.optBoolean("archived")}
  count.text=visible.size.toString()+" заметок"
  if(visible.isEmpty()){list.addView(TextView(this).apply{text=if(search.text.isEmpty())"Пока пусто.\nНажми «Новая заметка», чтобы записать мысль." else "Ничего не найдено.";textSize=15f;setTextColor(muted);gravity=Gravity.CENTER;setPadding(dp(18),dp(55),dp(18),dp(55))});return}
  visible.forEach{n->
   val item=LinearLayout(this).apply{orientation=1;setPadding(dp(16),dp(14),dp(16),dp(12));background=shape(Color.WHITE,dp(15));elevation=dp(1).toFloat();setOnClickListener{edit(n)}}
   val head=LinearLayout(this).apply{orientation=0;gravity=Gravity.CENTER_VERTICAL}
   head.addView(TextView(this).apply{text=n.optString("title").ifBlank{"Без названия"};textSize=17f;setTextColor(ink);typeface=Typeface.DEFAULT_BOLD},LinearLayout.LayoutParams(0,-2,1f))
   if(n.optBoolean("pinned"))head.addView(TextView(this).apply{text="◆";setTextColor(blue)})
   item.addView(head)
   if(n.optString("body").isNotBlank())item.addView(TextView(this).apply{text=n.optString("body");textSize=14f;setTextColor(muted);maxLines=3;setPadding(0,dp(7),0,dp(7))})
   item.addView(TextView(this).apply{text=SimpleDateFormat("dd MMM · HH:mm",Locale.getDefault()).format(Date(n.optLong("updated")));textSize=11f;setTextColor(muted)})
   list.addView(item,LinearLayout.LayoutParams(-1,-2).apply{bottomMargin=dp(10)})
  }
 }
 private fun edit(old:JSONObject?){
  val title=EditText(this).apply{hint="Заголовок";textSize=18f;setText(old?.optString("title")?:"")}
  val body=EditText(this).apply{hint="Начни писать…";textSize=15f;gravity=Gravity.TOP;minLines=7;setText(old?.optString("body")?:"")}
  val box=LinearLayout(this).apply{orientation=1;setPadding(dp(20),dp(8),dp(20),0);addView(title);addView(body,LinearLayout.LayoutParams(-1,dp(190)).apply{topMargin=dp(8)})}
  val dlg=AlertDialog.Builder(this).setTitle(if(old==null)"Новая заметка" else "Редактировать").setView(box).setPositiveButton("Сохранить",null).setNegativeButton("Отмена",null).apply{if(old!=null)setNeutralButton("Ещё",null)}.create()
  dlg.setOnShowListener{
   dlg.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener{
    val t=title.text.toString().trim();val b=body.text.toString().trim()
    if(t.isEmpty()&&b.isEmpty()){title.error="Добавь заголовок или текст";return@setOnClickListener}
    val n=old?:JSONObject().put("id",UUID.randomUUID().toString()).also{notes.add(it)}
    n.put("title",t).put("body",b).put("updated",System.currentTimeMillis()).put("pinned",n.optBoolean("pinned")).put("archived",n.optBoolean("archived"))
    save();dlg.dismiss();render()
   }
   if(old!=null)dlg.getButton(AlertDialog.BUTTON_NEUTRAL).setOnClickListener{
    val choices=arrayOf(if(old.optBoolean("pinned"))"Открепить" else "Закрепить",if(old.optBoolean("archived"))"Вернуть из архива" else "В архив","Удалить")
    AlertDialog.Builder(this).setTitle("Действия").setItems(choices){_,which->
     when(which){0->old.put("pinned",!old.optBoolean("pinned"));1->old.put("archived",!old.optBoolean("archived"));2->notes.remove(old)}
     old.put("updated",System.currentTimeMillis());save();render();dlg.dismiss()
    }.show()
   }
  };dlg.show()
 }
 private fun error(s:String){AlertDialog.Builder(this).setTitle("Rust Notes").setMessage(s).setPositiveButton("OK",null).show()}
 private fun shape(c:Int,r:Int)=android.graphics.drawable.GradientDrawable().apply{setColor(c);cornerRadius=r.toFloat()}
 private fun dp(v:Int)=(v*resources.displayMetrics.density).toInt()
}
