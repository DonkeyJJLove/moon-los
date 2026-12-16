using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using System.Windows.Forms;

// Single local writer. Hashes detect inconsistent replay, not an operator editing all files.
partial class Tray {
 class Entry {
  public string id,utc,state,text,proof,previous,hash,operation;
  public int schema,revision;
 }
 class CaseDraft {
  public string text="",state,proof="",initial,revision;
  public bool linked;
  public bool Dirty {get{return text.Length!=0||state!=initial||linked;}}
 }
 CaseDraft editing;
 CaseDraft CleanCase(string id){
  string state=LastState(id);
  return new CaseDraft{initial=state,state=state,revision=Tail(ForKey(entries,id))};
 }
 readonly CheckBox attachFacts=new CheckBox{Dock=DockStyle.Top,Height=33,AutoEllipsis=true,
    Text="Powiąż dane okna z ustaleniem",AccessibleName="Powiąż dane okna ze sprawą"};
 string attached="";
 bool simulateReadFailure;
 static string DigestCase(string text){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(text))).Replace("-","");
 }
 static string DigestValues(params object[] values){return DigestCase(new JavaScriptSerializer().Serialize(values));}
 static string Proof(Signal x){
  return x==null||String.IsNullOrWhiteSpace(x.facts)?"":DigestValues("facts-v1",x.id,x.facts);
 }
 static string EntryHash(Entry r){
  return DigestValues(r.schema,r.id,r.revision,r.previous,r.operation,r.utc,r.state,r.text,r.proof);
 }
 static string Tail(List<Entry> history){return history.Count==0?"":history.Last().hash;}
 static bool HexId(string id){return id!=null&&id.Length==64&&id.All(c=>Uri.IsHexDigit(c));}
 Dictionary<string,List<Entry>> LoadEntries(){
  var result=new Dictionary<string,List<Entry>>();
  if(!Directory.Exists(storeDir))return result;
  var js=new JavaScriptSerializer();
  foreach(string path in Directory.GetFiles(storeDir,"*.json").OrderBy(p=>p,StringComparer.Ordinal)){
   string raw=File.ReadAllText(path);
   Entry r=js.Deserialize<Entry>(raw);
   if(r==null||!HexId(r.id)||!outcome.Items.Contains(r.state)||r.text==null)throw new InvalidDataException("Niepoprawny wpis.");
   DateTime.Parse(r.utc,CultureInfo.InvariantCulture,DateTimeStyles.RoundtripKind);
   List<Entry> history;
   if(!result.TryGetValue(r.id,out history))result.Add(r.id,history=new List<Entry>());
   if(r.schema==0&&r.hash==null&&r.operation==null&&r.revision==0&&!history.Any(e=>e.schema!=0)){
    r.hash=DigestValues(Tail(history),raw);
   }else if(r.schema!=1||r.revision!=history.Count+1||r.previous!=Tail(history)||
            !HexId(r.operation)||r.hash!=EntryHash(r)||(!String.IsNullOrEmpty(r.proof)&&!HexId(r.proof))||
            (Closes(r.state)&&!HexId(r.proof)))throw new InvalidDataException("Niespójna rewizja sprawy.");
   history.Add(r);
  }
  return result;
 }
 void ReadCases(){
  try{entries=LoadEntries();storeError=false;}
  catch(Exception e){storeError=true;Journal.Log("Sprawy","Odczyt wstrzymany",e.GetType().Name);}
 }
 static bool Closes(string state){return state=="Wyjaśniona"||state=="Fałszywy alarm";}
 static List<Entry> ForKey(Dictionary<string,List<Entry>> all,string id){
  List<Entry> history;
  return all.TryGetValue(id,out history)?history:new List<Entry>();
 }
 bool SameTarget(string evidenceId){
  return CurrentBatch()&&chosen!=null&&chosen.id==activeId&&CaseKey(batch.run,chosen)==activeId&&
   alerts.SelectedItems.Count==1&&alerts.SelectedItems[0].Tag==chosen&&
   (String.IsNullOrEmpty(evidenceId)||evidenceId==Proof(chosen));
 }
 void CommitCase(Entry r){
  var known=ForKey(entries,r.id);
  r.schema=1;r.previous=Tail(known);r.revision=known.Count+1;
  r.operation=DigestValues(r.id,r.previous,r.revision,r.state,r.text,r.proof);
  r.hash=EntryHash(r);
  Directory.CreateDirectory(storeDir);
  using(var token=new FileStream(Path.Combine(storeDir,".write.lock"),FileMode.OpenOrCreate,FileAccess.Write,FileShare.None)){
   var disk=LoadEntries();
   var persisted=ForKey(disk,r.id);
   if(!SameTarget(r.proof))throw new IOException("Zmieniono próbę lub dane okna.");
   if(Tail(persisted)!=r.previous){
    // The local move may have completed before an acknowledgment was lost.
    if(persisted.Count==r.revision&&persisted.Last().operation==r.operation){entries=disk;return;}
    throw new IOException("Nowsza wersja sprawy. Porównaj historię przed ponowieniem.");
   }
   string file=Path.Combine(storeDir,"v1-"+r.id+"-"+r.revision.ToString("D10",CultureInfo.InvariantCulture)+".json");
   string tmp=file+"."+Guid.NewGuid().ToString("N")+".tmp";
   string json=new JavaScriptSerializer().Serialize(r);
   try{
    using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
    using(var writer=new StreamWriter(stream)){writer.Write(json);writer.Flush();stream.Flush(true);}
    if(File.ReadAllText(tmp)!=json||!SameTarget(r.proof))throw new IOException("Zapis wstrzymany. Sprawdź bieżącą próbę.");
    File.Move(tmp,file);
   }finally{if(File.Exists(tmp))File.Delete(tmp);}
   if(testing&&simulateReadFailure)throw new IOException("Test odczytu końcowego.");
   if(File.ReadAllText(file)!=json)throw new InvalidDataException("Inny wpis docelowy.");
   var confirmed=LoadEntries();
   var history=ForKey(confirmed,r.id);
   if(history.Count!=r.revision||Tail(history)!=r.hash||!SameTarget(r.proof))throw new IOException("Brak potwierdzenia docelowego.");
   entries=confirmed;
  }
 }
}
