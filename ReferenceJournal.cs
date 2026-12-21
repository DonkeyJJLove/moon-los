using System;
using System.IO;
using System.Linq;
using System.Text;
using System.Globalization;
using System.Collections.Generic;
using System.Web.Script.Serialization;

// A private, append-only series of operator comparisons. Never a training dataset.
partial class Tray {
 sealed class ReferenceRow {
  public int n;
  public string utc;
  public int[] counts;
  public string context;
 }
 sealed class ReferenceFrame {
  public int schema,rev;
  public string run,prior,utc,action,hash;
  public bool paused;
  public ReferenceRow[] active,previous;
 }
 string referenceTail="",referenceError="",referenceTestPath;
 bool referenceBlocked;
 string ReferenceDirectory(){
  if(testing)return referenceTestPath;
  return Path.Combine(Journal.dir,"references",DigestCase(referenceRun));
 }
 static string ReferenceContext(Observation x){
  return DigestValues(x.monitor,x.observer,x.observer_source,x.model_ids);
 }
 static ReferenceRow[] CaptureReference(List<Observation> rows){
  if(rows==null)return null;
  return rows.Select(p=>new ReferenceRow{n=p.number,utc=p.time,counts=p.counts.Select(k=>k.Value).ToArray(),
       context=p.provenance??ReferenceContext(p)}).ToArray();
 }
 static List<Observation> RestoreReference(ReferenceRow[] rows){
  if(rows==null)return null;
  if(rows.Length!=20)throw new InvalidDataException();
  var result=new List<Observation>();
  DateTimeOffset previous=DateTimeOffset.MinValue;
  foreach(var x in rows){
   DateTimeOffset at;
   if(x==null||x.n<1||!HexId(x.context)||x.counts==null||x.counts.Length!=4||x.counts.Any(c=>c<0||c>4096)||
      !DateTimeOffset.TryParse(x.utc,CultureInfo.InvariantCulture,DateTimeStyles.None,out at)||
      (result.Count>0&&(result.Last().number+1!=x.n||at<=previous||(at-previous).TotalSeconds>90)))throw new InvalidDataException();
   previous=at;
   result.Add(new Observation{number=x.n,time=x.utc,counts=x.counts.Select(k=>(int?)k).ToArray(),provenance=x.context});
  }
  return result;
 }
 static string ReferenceHash(ReferenceFrame f){
  return DigestValues(f.schema,f.rev,f.run,f.prior,f.utc,f.action,f.paused,f.active,f.previous);
 }
 ReferenceFrame ReadReferences(List<string> lines){
  string directory=ReferenceDirectory();
  if(String.IsNullOrEmpty(directory)||!Directory.Exists(directory))return null;
  var js=new JavaScriptSerializer();
  string tail="";
  int n=0;
  ReferenceFrame last=null;
  foreach(string file in Directory.GetFiles(directory,"*.json").OrderBy(s=>s,StringComparer.Ordinal)){
   if(new FileInfo(file).Length>65536)throw new InvalidDataException();
   var f=js.Deserialize<ReferenceFrame>(File.ReadAllText(file));
   var expected=(++n).ToString("D10",CultureInfo.InvariantCulture)+".json";
   if(f==null||f.schema!=1||f.rev!=n||f.run!=DigestCase(referenceRun)||f.prior!=tail||Path.GetFileName(file)!=expected||
      !HexId(f.hash)||f.hash!=ReferenceHash(f)||f.paused&&f.active==null)throw new InvalidDataException();
   RestoreReference(f.active);RestoreReference(f.previous);
   tail=f.hash;last=f;
   lines.Add("R1."+n+"   ·   "+f.action+"   ·   "+(f.active==null?"bez wzorca":"#"+f.active[0].n+"–"+f.active[19].n));
  }
  return last;
 }
 void ReloadReferences(){
  reference=previousReference=null;pausedReference=false;referenceVersion=0;referenceLog.Clear();
  referenceTail=referenceError="";referenceBlocked=false;
  try{
   var lines=new List<string>();
   var f=ReadReferences(lines);
   if(f==null)return;
   reference=RestoreReference(f.active);previousReference=RestoreReference(f.previous);
   referenceTail=f.hash;referenceVersion=f.rev;pausedReference=f.paused;referenceLog.AddRange(lines);
  }catch(Exception e){
   referenceError="Nie można potwierdzić historii wzorca. Zapis wstrzymany. "+e.GetType().Name;
   referenceBlocked=true;
  }
 }
 bool ReferenceChange(string action){
  try{
   if(referenceBlocked||!CurrentBatch()||referenceRun!=batch.run)throw new InvalidOperationException("scope");
   var a=reference;var b=previousReference;bool pause=pausedReference;
   switch(action){
    case "Zatwierdzono":
     if(!CanUse(preview))throw new InvalidOperationException("preview");
     a=preview;b=reference;pause=false;break;
    case "Wstrzymano":case "Wznowiono":
     if(a==null||pause!=(action=="Wznowiono"))throw new InvalidOperationException("pause");
     pause=!pause;break;
    case "Przywrócono":
     if(a==null&&b==null)throw new InvalidOperationException("restore");
     a=previousReference;b=reference;pause=false;break;
    default:throw new InvalidOperationException("action");
   }
   var f=new ReferenceFrame{schema=1,rev=referenceVersion+1,run=DigestCase(referenceRun),prior=referenceTail,
     utc=DateTime.UtcNow.ToString("o"),action=action,paused=pause,active=CaptureReference(a),previous=CaptureReference(b)};
   RestoreReference(f.active);RestoreReference(f.previous);
   f.hash=ReferenceHash(f);
   string dir=ReferenceDirectory();
   Directory.CreateDirectory(dir);
   var last=ReadReferences(new List<string>());
   if((last==null?"":last.hash)!=referenceTail)throw new InvalidDataException();
   string file=Path.Combine(dir,f.rev.ToString("D10",CultureInfo.InvariantCulture)+".json");
   string tmp=file+"."+Guid.NewGuid().ToString("N")+".tmp";
   byte[] bytes=Encoding.UTF8.GetBytes(new JavaScriptSerializer().Serialize(f));
   using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None)){
    stream.Write(bytes,0,bytes.Length);stream.Flush(true);
   }
   try{
    if(!CurrentBatch())throw new InvalidOperationException("scope");
    File.Move(tmp,file);
   }finally{if(File.Exists(tmp))File.Delete(tmp);}
   ReloadReferences();
   if(referenceBlocked||referenceTail!=f.hash||referenceVersion!=f.rev)throw new InvalidDataException();
   if(action=="Zatwierdzono"||action=="Przywrócono")preview=null;
   Journal.Log("Wzorzec",action,"R1."+referenceVersion);
   return true;
  }catch(Exception e){
   referenceError="Nie potwierdzono zmiany. Sprawdź próbę i historię. "+e.GetType().Name;
   return false;
  }finally{DescribeBase();}
 }
 void TestReferences(){
  if(!testing)throw new InvalidOperationException();
  string dir=Path.Combine(Path.GetTempPath(),"los-reference-"+Guid.NewGuid().ToString("N"));
  referenceTestPath=dir;
  try{
   if(!ReferenceChange("Zatwierdzono"))throw new Exception("Reference save: "+referenceError);
   focusRun=null;RenderHunter();
   if(referenceVersion!=1||!CanUse(reference))throw new Exception("Lost approved reference after reloading run");
   string old=referenceTail;
   if(!ReferenceChange("Wstrzymano"))throw new Exception("Reference pause");
   ReloadReferences();
   if(!pausedReference||referenceVersion!=2||referenceTail==old)throw new Exception("Lost reference pause");
   if(!ReferenceChange("Wznowiono"))throw new Exception("Reference resume: "+referenceError);
   if(!ReferenceChange("Przywr\u00f3cono"))throw new Exception("Reference undo: "+referenceError);
   if(reference!=null)throw new Exception("Reference undo active");
   if(!ReferenceChange("Przywr\u00f3cono"))throw new Exception("Reference redo: "+referenceError);
   if(referenceVersion!=5||!CanUse(reference))throw new Exception("Reference redo validity: rev="+referenceVersion+" focus="+focusNumber+" run="+referenceRun+" batch="+batch.run);
   PreviewBase();
   referenceTestPath=Path.Combine(dir,"0000000001.json");
   if(ReferenceChange("Zatwierdzono")||preview==null||referenceVersion!=5||referenceError=="")throw new Exception("Reference fault");
   referenceTestPath=dir;ReloadReferences();
   if(!CanUse(reference)||referenceVersion!=5)throw new Exception("Reference recovery");
   var first=index[reference[0].number];
   int? saved=first.counts[0];first.counts[0]=saved+1;
   if(CanUse(reference))throw new Exception("Changed reference evidence");
   first.counts[0]=saved;
   string key=referenceRun;referenceRun=key+"-other";ReloadReferences();
   if(!referenceBlocked||reference!=null)throw new Exception("Cross-run reference");
   referenceRun=key;ReloadReferences();
   if(!CanUse(reference))throw new Exception("Failed recovery after trial switch");
   File.WriteAllText(Path.Combine(dir,"0000000002.json"),"{}");
   ReloadReferences();
   if(!referenceBlocked||reference!=null||ReferenceChange("Zatwierdzono"))throw new Exception("Damaged reference");
  }finally{
   referenceTestPath=null;preview=null;ReloadReferences();
   if(Directory.Exists(dir))Directory.Delete(dir,true);
  }
 }
}
