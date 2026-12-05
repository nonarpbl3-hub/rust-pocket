use jni::objects::{JObject,JString};
use jni::sys::{jboolean,jstring,JNI_FALSE,JNI_TRUE};
use jni::JNIEnv;
use serde_json::{json,Value};
use std::fs::{self,File};
use std::io::Write;
use std::path::Path;

fn js(env:&mut JNIEnv,s:JString)->Result<String,String>{Ok(env.get_string(&s).map_err(|e|e.to_string())?.into())}
fn out(env:&mut JNIEnv,s:String)->jstring{env.new_string(s).map(|v|v.into_raw()).unwrap_or(std::ptr::null_mut())}
fn normalize(v:Value)->Result<Vec<Value>,String>{
 let a=v.as_array().ok_or("Expected a JSON array")?;
 let mut n=Vec::new();
 for x in a {
  if !x.is_object(){return Err("Invalid note object".into())}
  n.push(json!({"id":x["id"].as_str().ok_or("Missing note id")?,"title":x["title"].as_str().unwrap_or(""),"body":x["body"].as_str().unwrap_or(""),"updated":x["updated"].as_i64().unwrap_or(0),"pinned":x["pinned"].as_bool().unwrap_or(false),"archived":x["archived"].as_bool().unwrap_or(false)}));
 }
 n.sort_by(|a,b|b["pinned"].as_bool().cmp(&a["pinned"].as_bool()).then_with(||b["updated"].as_i64().cmp(&a["updated"].as_i64())));
 Ok(n)
}
#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_notes_MainActivity_nativeLoadNotes(mut e:JNIEnv,_o:JObject,p:JString)->jstring{
 let r=(||->Result<String,String>{let p=js(&mut e,p)?;let d=match fs::read_to_string(p){Ok(s)=>s,Err(x) if x.kind()==std::io::ErrorKind::NotFound=>"[]".into(),Err(x)=>return Err(x.to_string())};let v:Value=serde_json::from_str(&d).map_err(|x|x.to_string())?;serde_json::to_string(&normalize(v)?).map_err(|x|x.to_string())})();
 match r{Ok(s)=>out(&mut e,s),Err(x)=>{let _=e.throw_new("java/lang/IllegalStateException",x);std::ptr::null_mut()}}
}
#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_notes_MainActivity_nativeSaveNotes(mut e:JNIEnv,_o:JObject,p:JString,d:JString)->jboolean{
 let r=(||->Result<(),String>{let p=js(&mut e,p)?;let d=js(&mut e,d)?;let v:Value=serde_json::from_str(&d).map_err(|x|x.to_string())?;let data=serde_json::to_vec_pretty(&normalize(v)?).map_err(|x|x.to_string())?;let dst=Path::new(&p);fs::create_dir_all(dst.parent().ok_or("Invalid path")?).map_err(|x|x.to_string())?;let tmp=dst.with_extension("json.tmp");{let mut f=File::create(&tmp).map_err(|x|x.to_string())?;f.write_all(&data).map_err(|x|x.to_string())?;f.sync_all().map_err(|x|x.to_string())?;}fs::rename(tmp,dst).map_err(|x|x.to_string())?;Ok(())})();
 match r{Ok(())=>JNI_TRUE,Err(x)=>{let _=e.throw_new("java/lang/IllegalStateException",x);JNI_FALSE}}
}
#[no_mangle]
pub extern "system" fn Java_com_nonarpbl3_notes_MainActivity_nativeSearchNotes(mut e:JNIEnv,_o:JObject,d:JString,q:JString)->jstring{
 let r=(||->Result<String,String>{let d=js(&mut e,d)?;let q=js(&mut e,q)?.to_lowercase();let v:Value=serde_json::from_str(&d).map_err(|x|x.to_string())?;let a=normalize(v)?;let a:Vec<Value>=a.into_iter().filter(|n|q.is_empty()||n["title"].as_str().unwrap_or("").to_lowercase().contains(&q)||n["body"].as_str().unwrap_or("").to_lowercase().contains(&q)).collect();serde_json::to_string(&a).map_err(|x|x.to_string())})();
 match r{Ok(s)=>out(&mut e,s),Err(x)=>{let _=e.throw_new("java/lang/IllegalArgumentException",x);std::ptr::null_mut()}}
}
#[cfg(test)] mod tests{use super::*;#[test]fn pinned_sort(){let v=json!([{"id":"a","updated":1},{"id":"b","updated":2,"pinned":true}]);let n=normalize(v).unwrap();assert_eq!(n[0]["id"],"b");}#[test]fn rejects_object(){assert!(normalize(json!({"bad":1})).is_err());}}
