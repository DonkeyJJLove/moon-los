using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Web.Script.Serialization;

sealed class WindowRoute {
 public string Run,Utc,Case,Basis,Episode;
 public int Number,Generation,Origin,Range;
 public string Identity {get{return Run+"|"+Number+"|"+Utc;}}
 public static WindowRoute From(string run,int number,string utc,string exact,int page,int range){
  if(number<1||String.IsNullOrEmpty(run)||String.IsNullOrEmpty(utc))throw new InvalidDataException("Brak klucza okna");
  return new WindowRoute{Run=run,Number=number,Utc=utc,Case=exact,Origin=page,Range=range};
 }
 public bool Matches(WindowAnalysis r){
  return r!=null&&r.run==Run&&r.number==Number&&r.utc==Utc&&
   (String.IsNullOrEmpty(Case)||r.choices.Any(c=>c.key==Case&&(Basis==null||c.basis==Basis)));
 }
}

sealed class WindowAnalysisCache {
 class Slot {public string key;public WindowAnalysis data;public long bytes;}
 readonly LinkedList<Slot> list=new LinkedList<Slot>();
 long bytes;
 public WindowAnalysis Find(string key){
  var hit=list.FirstOrDefault(x=>x.key==key);
  if(hit==null)return null;
  list.Remove(hit);list.AddFirst(hit);return hit.data;
 }
 public void Add(string key,WindowAnalysis value){
  long size=value.cost;
  if(size<=0||size>32*1024*1024)return;
  var old=list.FirstOrDefault(x=>x.key==key);
  if(old!=null){bytes-=old.bytes;list.Remove(old);}
  while(list.Count>=8||bytes+size>32*1024*1024){bytes-=list.Last.Value.bytes;list.RemoveLast();}
  list.AddFirst(new Slot{key=key,data=value,bytes=size});bytes+=size;
 }
}
