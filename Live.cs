using System;
using System.IO;
using System.Linq;
using System.Diagnostics.Eventing.Reader;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;
using System.Collections.Generic;
using System.Web.Script.Serialization;
class Feed {
 public string Name{get;set;} public bool On{get;set;} public bool Auto{get;set;} public int Normal{get;set;} public int Fast{get;set;} public int Threshold{get;set;}
 public int Calm{get;set;}
 public long Cursor=-1,Total,Reads; public int Wait,Quiet;public string State="oczekuje",Last="—",Why="start",Ids="";
 public DateTime Due=DateTime.MinValue,Seen=DateTime.MinValue;
 public Feed(){Calm=3;Auto=true;Normal=30;Fast=5;Threshold=3;}
 public Feed Snapshot(){return (Feed)MemberwiseClone();}
 static void Commit(Feed dest,Feed f){
  dest.Cursor=f.Cursor;dest.Total=f.Total;dest.Reads=f.Reads;dest.Wait=f.Wait;dest.Quiet=f.Quiet;dest.State=f.State;
  dest.Last=f.Last;dest.Why=f.Why;dest.Ids=f.Ids;dest.Due=f.Due;dest.Seen=f.Seen;
 }
 public static void CommitBatch(IList<Feed> items,IList<Feed> next,Action persist){
  if(items.Count!=next.Count||items.Where((t,i)=>t.Name!=next[i].Name).Any())throw new InvalidOperationException("Zmieniono źródła.");
  persist();
  for(int i=0;i<items.Count;i++)Commit(items[i],next[i]);
 }
 static void VerifyTail(FileStream stream,byte[] expected){
  var bytes=new byte[expected.Length];
  for(int n=0;n<bytes.Length;){
   int read=stream.Read(bytes,n,bytes.Length-n);
   if(read<=0)throw new IOException("Niepełny zapis kanałów.");
   n+=read;
  }
  if(!bytes.SequenceEqual(expected))throw new IOException("Niezgodne potwierdzenie kanałów.");
 }
 public static void Append(string file,string[] lines,string batch=null,Action afterData=null){
  byte[] bytes=System.Text.Encoding.UTF8.GetBytes(string.Join(Environment.NewLine,lines)+Environment.NewLine);
  using(var log=new FileStream(file,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.Read)){
   long previous=log.Length;log.Position=previous;
   try{
    if(previous>0){log.Position=previous-1;if(log.ReadByte()!=10)log.WriteByte(10);}
    long begin=log.Position;
    log.Write(bytes,0,bytes.Length);log.Flush(true);
    if(afterData!=null)afterData();
    if(batch!=null){
     // Time the persisted payload, never the beginning of a measurement.
     string sha;
     using(var hash=System.Security.Cryptography.SHA256.Create())
      sha=BitConverter.ToString(hash.ComputeHash(System.Text.Encoding.UTF8.GetBytes(string.Join("\n",lines)))).Replace("-","");
     string receipt=new JavaScriptSerializer().Serialize(new {commit=batch,rows=lines.Length,sha256=sha,available=DateTime.UtcNow.ToString("o")});
     byte[] marker=System.Text.Encoding.UTF8.GetBytes(receipt+Environment.NewLine);
     log.Write(marker,0,marker.Length);log.Flush(true);
     using(var read=new FileStream(file,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)){
      read.Position=begin;
      VerifyTail(read,bytes);VerifyTail(read,marker);
      if(read.Position!=read.Length)throw new IOException("Zmieniona końcówka odczytu.");
     }
    }
   }
   catch{log.SetLength(previous);log.Flush(true);throw;}
  }
 }
 public static int Pace(bool auto,int normal,int fast,int threshold,int n,bool error,ref int quiet,int previous,int calm=3){
  if(!auto)return normal;
  if(error||n>=threshold){quiet=0;return fast;}
  quiet++;return previous==fast&&quiet<calm?fast:normal;
 }
 static long Edge(string name,bool reverse){
  var q=new EventLogQuery(name,PathType.LogName,"*");q.ReverseDirection=reverse;
  using(var r=new EventLogReader(q))using(var e=r.ReadEvent())return e==null?0:e.RecordId.Value;
 }
 public string Read(string run,string session,string batch){
  var clock=System.Diagnostics.Stopwatch.StartNew();
  DateTime now=DateTime.UtcNow;var groups=new Dictionary<string,int>();int count=0;bool severe=false;int old=Wait;DateTime from=Seen;
  try{
   long last=Edge(Name,true),first=Edge(Name,false);bool start=Cursor<0;bool reset=!start&&(last<Cursor||Cursor+1<first);
   long pos=start? -1:reset?Math.Max(0,first-1):Cursor;
   string filter=start?"*[System[TimeCreated[timediff(@SystemTime) <= 60000] and EventRecordID <= "+last+"]]":"*[System[EventRecordID > "+pos+" and EventRecordID <= "+last+"]]";
   if(start||last>pos)using(var r=new EventLogReader(new EventLogQuery(Name,PathType.LogName,filter))){
    while(count<2048)using(var rec=r.ReadEvent()){
     if(rec==null)break;
     if(rec.RecordId.Value<=pos||rec.RecordId.Value>last)throw new IOException();
     pos=rec.RecordId.Value;var k=rec.Id+"/"+(rec.Level??0);int n;groups.TryGetValue(k,out n);groups[k]=n+1;count++;
     severe|=rec.Level==1||rec.Level==2;
    }
   }
   if(count==0){if(!start&&pos<last)throw new IOException();pos=last;}
   Cursor=pos;State=reset?"luka":pos<last?"kolejka":start?"pierwsze 60 s":"OK";Reads++;Total+=count;
   Wait=Pace(Auto,Normal,Fast,Threshold,count,severe||pos<last,ref Quiet,Wait,Calm);
   Why=!Auto?"stałe tempo":pos<last?"zaległości":severe?"poziom 1–2":count>=Threshold?"próg liczby zdarzeń":Wait==Fast?"wyciszanie "+Quiet+"/"+Calm:"spokojnie";
   Last=count.ToString();Ids=string.Join("    ",groups.Select(x=>x.Key+" × "+x.Value));
  }catch(Exception e){State="brak";Why=e.GetBaseException().GetType().Name;Last="—";Ids="";Wait=Math.Max(Normal,30);groups.Clear();}
  if(State!="brak")Seen=now;
  Due=now.AddSeconds(Wait);
  var item=new {run=run,session=session,batch=batch,elapsed_ms=clock.ElapsedMilliseconds,utc=now.ToString("o"),from=from.ToString("o"),name=Name,state=State,count=Last,ids=groups,pace=Wait,cursor=Cursor,reason=Why,changed=old!=Wait,prior=old};
  return new JavaScriptSerializer().Serialize(item);
 }
}
partial class Studio {
 List<Feed> feeds=new List<Feed>();
 ListView liveList,changes;Label liveInfo;CheckBox active,adapt;NumericUpDown slow,fast,trigger,calm;
 Timer sampler=new Timer{Interval=1000};bool sampling;Button use;
 static string Short(string s){return s.Replace("Microsoft-Windows-","").Replace("/Operational","");}
 static readonly string[] defaults={"PowerShell/Operational","WMI-Activity/Operational","Hyper-V-VmSwitch-Operational","AppModel-Runtime/Admin","Security-Mitigations/KernelMode","NetworkProfile/Operational","Ntfs/Operational","Kernel-PnP/Device Management","WindowsUpdateClient/Operational","CodeIntegrity/Operational","GroupPolicy/Operational","Windows Firewall With Advanced Security/Firewall"};
 void InitFeeds(){
  var path=Path.Combine(dir,"sources.json");List<Feed> prefs=new List<Feed>();
  if(File.Exists(path))prefs=js.Deserialize<List<Feed>>(File.ReadAllText(path));
  var names=EventLogSession.GlobalSession.GetLogNames().Where(n=>n!="Security").ToArray();
  int available=Math.Max(0,24-prefs.Count(y=>y.On&&names.Contains(y.Name)));
  foreach(string n in names.OrderByDescending(n=>defaults.Contains(n.Replace("Microsoft-Windows-",""))).ThenBy(n=>n)){
   var prior=prefs.FirstOrDefault(y=>y.Name==n);
   bool automatic=prior==null&&available>0&&defaults.Contains(n.Replace("Microsoft-Windows-",""));
   if(automatic)available--;
   var x=new Feed{Name=n,On=prior==null?automatic:prior.On};
   if(prior!=null){x.Calm=Math.Max(1,Math.Min(12,prior.Calm));x.Auto=prior.Auto;x.Normal=Math.Min(300,Math.Max(5,prior.Normal));x.Fast=Math.Min(x.Normal,Math.Max(3,prior.Fast));x.Threshold=Math.Min(2000,Math.Max(1,prior.Threshold));}
   feeds.Add(x);
  }
  var p=pages[1];liveList=Grid("Kanał|275","Tryb|86","Odczyt|85","Zdarz.|65","Suma|67","Tempo|68","Powód|195","Czas|86");
  p.Controls.Add(liveList);
  foreach(var x in feeds){var item=new ListViewItem(new[]{Short(x.Name),"","","","","","",""});item.Tag=x;liveList.Items.Add(item);}
  var bottom=new Panel{Dock=DockStyle.Bottom,Height=222};p.Controls.Add(bottom);
  changes=Grid("Czas|95","Zmiana tempa|142","Źródło|268","Przyczyna|310");bottom.Controls.Add(changes);
  liveInfo=Line("",46,accent);bottom.Controls.Add(liveInfo);
  var f=Bar(52);active=Toggle("Odczyt");adapt=Toggle("Adaptacja");slow=Num(5,300,30);fast=Num(3,300,5);trigger=Num(1,2000,3);calm=Num(1,12,3);calm.Width=52;
  Add(f,active,adapt,"Stałe s",slow,"Szybkie s",fast,"Próg",trigger,"Wyciszenie",calm);use=Btn("Zastosuj",ApplyFeed);f.Controls.Add(use);bottom.Controls.Add(f);
  liveList.SelectedIndexChanged+=(s,e)=>{
   if(liveList.SelectedItems.Count==0)return;
   CaptureDraft();RestoreDraft((Feed)liveList.SelectedItems[0].Tag);
  };
  f.Controls.Add(Btn("Odrzuć szkic",()=>{if(draftFeed!=null){feedDrafts.Remove(draftFeed.Name);RestoreDraft(draftFeed);}}));
  p.Controls.Add(Line("Wybierz kanał, zmień parametry i kliknij Zastosuj. Wyciszenie określa liczbę spokojnych próbek.",32,muted));
  if(feeds.Count>0)liveList.Items[0].Selected=true;RenderFeeds();
  sampler.Tick+=(s,e)=>TickFeed();
 }
 void Describe(Feed x){liveInfo.Text=x.Name+"    /    "+x.Reads+" odczytów    /    "+x.Why+"\r\n"+x.Ids;}
 Feed draftFeed;
 readonly Dictionary<string,Feed> feedDrafts=new Dictionary<string,Feed>();
 void CaptureDraft(){
  var x=draftFeed;if(x==null)return;
  if(x.On==active.Checked&&x.Auto==adapt.Checked&&x.Normal==slow.Value&&x.Fast==fast.Value&&x.Threshold==trigger.Value&&x.Calm==calm.Value){feedDrafts.Remove(x.Name);return;}
  feedDrafts[x.Name]=new Feed{Name=x.Name,On=active.Checked,Auto=adapt.Checked,Normal=(int)slow.Value,Fast=(int)fast.Value,Threshold=(int)trigger.Value,Calm=(int)calm.Value};
 }
 void RestoreDraft(Feed f){
  draftFeed=f;Feed x;if(!feedDrafts.TryGetValue(f.Name,out x))x=f;
  active.Checked=x.On;adapt.Checked=x.Auto;slow.Value=x.Normal;fast.Value=x.Fast;trigger.Value=x.Threshold;calm.Value=x.Calm;Describe(f);
  liveInfo.Text+=(x!=f?"   ·   Szkic":"")+"   ·   "+(x.On?Math.Ceiling(3600.0/x.Normal):0)+"–"+(x.On?Math.Ceiling(3600.0/(x.Auto?x.Fast:x.Normal)):0)+" odczytów/h";
 }
 void ApplyFeed(){
  if(liveList.SelectedItems.Count==0||sampling)return;
  var x=(Feed)liveList.SelectedItems[0].Tag;
  CaptureDraft();Feed next;if(x!=draftFeed||!feedDrafts.TryGetValue(x.Name,out next))return;
  if(next.Fast>next.Normal)throw new IOException("Szybki odstęp nie może być dłuższy niż zwykły.");
  if(!x.On&&next.On&&feeds.Count(y=>y.On)>=24)throw new IOException("Limit 24 źródeł.");
  Save("sources.json",feeds.Select(y=>y==x?next:y).Select(y=>new{y.Name,y.On,y.Auto,y.Normal,y.Fast,y.Threshold,y.Calm}).ToArray());
  if(x.On!=next.On){x.Cursor=-1;x.Seen=DateTime.MinValue;x.State="oczekuje";x.Last="—";x.Ids="";}
  x.On=next.On;x.Auto=next.Auto;x.Normal=next.Normal;x.Fast=next.Fast;x.Threshold=next.Threshold;x.Calm=next.Calm;
  x.Due=DateTime.MinValue;x.Quiet=0;feedDrafts.Remove(x.Name);RestoreDraft(x);RenderFeeds();TickFeed();
 }
 void RenderFeeds(){
  liveList.BeginUpdate();
  foreach(ListViewItem item in liveList.Items){
   var x=(Feed)item.Tag;string[] a={x.On?x.Auto?"AUTO":"STAŁE":"wył.",x.On?x.State:"—",x.On?x.Last:"—",x.Total.ToString(),x.On?x.Wait+" s":"—",x.On?x.Why:"",x.Seen==DateTime.MinValue?"—":x.Seen.ToLocalTime().ToString("HH:mm:ss")};
   for(int i=0;i<a.Length;i++)if(item.SubItems[i+1].Text!=a[i])item.SubItems[i+1].Text=a[i];
   item.ForeColor=!x.On?muted:x.State=="brak"||x.State=="luka"?gold:x.Wait==x.Fast?accent:fg;
   if(item.Selected)Describe(x);
  }liveList.EndUpdate();
 }
 readonly string feedSession=Guid.NewGuid().ToString("N");
 async void TickFeed(){
  if(sampling||IsDisposed||paused)return;

  var due=feeds.Where(x=>x.On&&x.Due<=DateTime.UtcNow).ToList();if(due.Count==0)return;
  sampling=true;use.Enabled=false;
  try{
   var run=Path.GetFileName(Tray.ReadRun());if(String.IsNullOrEmpty(run))return;
   var next=due.Select(x=>x.Snapshot()).ToList();
   string batch=Guid.NewGuid().ToString("N");
   var lines=await Task.Run(()=>next.Select(x=>x.Read(run,feedSession,batch)).ToArray());if(IsDisposed||paused)return;
   if(run!=Path.GetFileName(Tray.ReadRun()))throw new IOException("Zmieniono próbę. Odczyt odrzucony.");
   string file=Path.Combine(dir,"feeds-"+DateTime.UtcNow.ToString("yyyyMMdd")+".jsonl");
   Feed.CommitBatch(due,next,()=>Feed.Append(file,lines,batch));
   foreach(var line in lines){
    var d=js.Deserialize<Dictionary<string,object>>(line);if(!(bool)d["changed"])continue;
    changes.Items.Insert(0,new ListViewItem(new[]{DateTime.Now.ToString("HH:mm:ss"),d["prior"]+" → "+d["pace"]+" s",Short((string)d["name"]),(string)d["reason"]}));
    if(changes.Items.Count>200)changes.Items.RemoveAt(200);
   }
   RenderFeeds();footer.Text="Źródła dodatkowe   "+feeds.Count(x=>x.On)+" aktywnych   •   "+feeds.Sum(x=>x.Reads)+" odczytów   •   "+feeds.Sum(x=>x.Total)+" zdarzeń od otwarcia   •   pełna historia lokalnie";
  }catch(Exception e){Journal.Log("Kanały","Zapis lub odczyt",e.GetType().Name);footer.Text=e.Message;}finally{sampling=false;if(!IsDisposed)use.Enabled=true;}
 }
}
