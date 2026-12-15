using System;
using System.IO;
using System.Text;
using System.Drawing;
using System.Diagnostics;
using System.Diagnostics.Eventing.Reader;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Threading;
using System.Net;
using System.Threading.Tasks;
using System.Runtime.InteropServices;
using System.Linq;
using System.Security.Cryptography;
partial class Tray : Form {
 EventLogWatcher watch;
 DateTime lastPush=DateTime.MinValue;
 Label live=new Label();
 internal static bool Verified(string dir){
  try{
   using(var hash=SHA256.Create()){
    foreach(var pin in Pins.Hashes){
     using(var stream=File.OpenRead(Path.Combine(pin.Key.EndsWith(".py")?Path.Combine(dir,"engine15"):dir,pin.Key))){
      if(BitConverter.ToString(hash.ComputeHash(stream)).Replace("-","").ToLowerInvariant()!=pin.Value)return false;
     }
    }
   }
   return true;
  }catch{return false;}
 }
 static EventLogWatcher Subscribe(){
  return new EventLogWatcher(new EventLogQuery(logs[2],PathType.LogName,"*[System[Provider[@Name='Microsoft-Windows-Windows Defender'] and (EventID=1116 or EventID=1118 or EventID=5001)]]"));
 }
 void Watch(){
  try{
   watch=Subscribe();
   watch.EventRecordWritten+=(s,e)=>{
    using(var ev=e.EventRecord){
     int id=ev==null?-1:ev.Id;
     if(!IsHandleCreated||IsDisposed)return;
     try{BeginInvoke((Action)(()=>{
      string t=id<0?"Przerwa w subskrypcji Defendera":"Defender • ID "+id+" • sprawdź Zabezpieczenia Windows";
      live.Text=DateTime.Now.ToString("HH:mm:ss")+"   "+t;live.ForeColor=Color.Orange;
      if((DateTime.UtcNow-lastPush).TotalSeconds>=30){lastPush=DateTime.UtcNow;Say(t);}
      if(Visible&&channels.SelectedIndex==2)RefreshEvents();
     }));}catch(InvalidOperationException){}
    }
   };
   watch.Enabled=true;live.Text="Defender • subskrypcja zdarzeń 1116, 1118, 5001 aktywna";
  }catch{live.Text="Defender • subskrypcja niedostępna";live.ForeColor=Color.Orange;}
 }
 static string root=AppDomain.CurrentDomain.BaseDirectory;
 static string[] logs={"System","Application","Microsoft-Windows-Windows Defender/Operational","Security"};
 static string[] labels={"System","Application","Defender","Security"};
 NotifyIcon icon=new NotifyIcon();
 ListView eventsList=new ListView();
 ComboBox channels=new ComboBox();
 TextBox details=new TextBox();
 Label status=new Label(),logInfo=new Label();
 System.Windows.Forms.Timer timer=new System.Windows.Forms.Timer();
 bool quitting=false,loading=false,polling=false,online=false;
 string prior="";
 Process child;
 static Color bg=Color.FromArgb(11,23,35),fg=Color.FromArgb(222,235,246),aqua=Color.FromArgb(100,230,210);
 [DllImport("kernel32.dll")] static extern IntPtr GetConsoleWindow();
 static void Open(string target){
  try{Process.Start(new ProcessStartInfo(target){UseShellExecute=true});}catch(Exception){MessageBox.Show("Nie udało się otworzyć wybranego widoku.");}
 }
 static void Viewer(bool elevated){
  try{
   string sys=Environment.SystemDirectory;
   var info=new ProcessStartInfo(Path.Combine(sys,"mmc.exe"),"\""+Path.Combine(sys,"eventvwr.msc")+"\""){UseShellExecute=true,WorkingDirectory=sys};
   if(elevated)info.Verb="runas";
   Process.Start(info);
  }catch(Exception){MessageBox.Show("Nie otwarto Podglądu zdarzeń. Uprawnienia monitora pozostają bez zmian.");}
 }
 static string FileAt(string name){return Path.Combine(root,name);}
 static string ReadRun(){
  var path=FileAt(@"runs\last.txt");
  if(!File.Exists(path))return null;
  var n=File.ReadAllText(path).Trim();
  if(!System.Text.RegularExpressions.Regex.IsMatch(n,@"^[0-9]{8}T[0-9]{12}Z$"))return null;
  return FileAt(Path.Combine("runs",n));
 }
 Studio studio;
 void OpenStudio(){ToggleView();OpenPage(10);}
 void Advice(){ToggleView();OpenPage(5);}
 void ToggleView(){
  Show();WindowState=FormWindowState.Normal;Activate();UpdateData("view");
 }
 void Say(string msg){
  icon.BalloonTipTitle="MOON ŁOŚ • Obserwacja";icon.BalloonTipText=msg;icon.ShowBalloonTip(5000);
 }
 static string State(){
  using(var f=new FileStream(Path.Combine(ReadRun(),"report.json"),FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))using(var reader=new StreamReader(f))return reader.ReadToEnd();
 }
 async void Poll(){
  if(polling)return;polling=true;
  try{
   var raw=await Task.Run(()=>State());
   var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(raw);
   var last=((System.Collections.ArrayList)d["latest"]);
   online=(string)d["status"]=="running" && (DateTime.UtcNow-DateTime.Parse((string)d["updated"]).ToUniversalTime()).TotalSeconds<125;
   if(!online||!Running())throw new Exception();
   if(last.Count==0){status.Text="Trwa pierwszy odczyt";return;}
   var ob=(Dictionary<string,object>)last[0];
   var age=DateTime.UtcNow-DateTime.Parse((string)d["updated"]).ToUniversalTime();
   var review=(bool)ob["review"];
   string flag=age.TotalSeconds>125?"Brak świeżych danych":review?"Do oceny":"Odczyt działa";
   if(d.ContainsKey("agents")){
    var agents=(Dictionary<string,object>)d["agents"];
    if(agents.ContainsKey("error"))flag="Brak oceny agentów";
    else if(agents.ContainsKey("issues")){
      var issues=(System.Collections.ArrayList)agents["issues"];
      if(issues.Count>0 && age.TotalSeconds<=125){
       var issue=(Dictionary<string,object>)issues[0];flag=issue["channel"]+" • "+(issue.ContainsKey("restored")?"Wznowiono odczyt":issue["cause"]);
      }
    }
   }
   status.Text=flag+"    |    Odczyty "+d["samples"]+"    |    Okna z luką "+d["gaps"]+"    |    Do "+DateTime.Parse((string)d["end"]).ToLocalTime().ToString("dd.MM HH:mm");
   icon.Text="ŁOŚ • Centrum • "+flag.Substring(0,Math.Min(43,flag.Length));
   icon.Icon=Icon;
   if(prior!=flag && flag!="Odczyt działa")Say(flag);
   prior=flag;
  }catch{
   online=false;status.Text="Monitor zatrzymany lub niedostępny. Dzienniki Windows można przeglądać niezależnie.";
   icon.Icon=Icon;icon.Text="MOON ŁOŚ • bez odczytu";prior="";
  }finally{polling=false;}
 }
 void StartMonitor(){
  try{
   studio.ResumeFeeds();if(!Verified(root)){MessageBox.Show("Nie uruchomiono silnika. Brak pliku lub zmiana SHA-256. Przywróć sprawdzoną wersję.");return;}
   if(stopping || Running() || (child!=null&&!child.HasExited)){Say("Monitor jest już uruchomiony.");return;}
   string exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Python\Python312\pythonw.exe");
   if(!File.Exists(exe)){MessageBox.Show("Wymagany jest lokalny Python 3.12.");return;}
   Journal.Log("Monitor","Żądanie startu");child=Process.Start(new ProcessStartInfo(exe,"-I -S -B monitor3.py --hours 72"){UseShellExecute=false,WorkingDirectory=Path.Combine(root,"engine15")});
   status.Text="Uruchamianie obserwacji…";
  }catch(Exception e){MessageBox.Show(e.Message);}
 }
 bool stopping=false;
 static bool Running(){
  var path=FileAt(@"runs\monitor.lock");
  if(!File.Exists(path))return false;
  using(var f=new FileStream(path,FileMode.Open,FileAccess.ReadWrite,FileShare.ReadWrite)){
   try{f.Lock(0,1);f.Unlock(0,1);return false;}catch(IOException){return true;}
  }
 }
 void StopMonitor(){Shutdown(false);}
 async void Shutdown(bool exit){
  if(stopping||(exit&&!ConfirmCaseClose())||MessageBox.Show(exit?"Zakończyć monitor i aplikację po bieżącym odczycie? Historia pozostanie na dysku.":"Wstrzymać monitor i pozostawić otwarte okno?",Text,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
  stopping=true;Journal.Log("Monitor","Żądanie zatrzymania");studio.PauseFeeds();Revoke();
  try{
   for(int j=0;j<180;j++){
    if(!Running()&&(child==null||child.HasExited)){
     Journal.Log("Monitor","Zatrzymany");if(exit){
      quitting=true;Close();}else {Poll();UpdateData("view");}return;
    }
    if(Running()&&!File.Exists(FileAt("STOP")))File.WriteAllText(FileAt("STOP"),"stop");
    status.Text="Domykam bieżący odczyt i zapisuję historię…";await Task.Delay(500);
   }
   MessageBox.Show("Nie potwierdzono zatrzymania w ciągu 90 s. Sprawdź stan.");
  }catch(Exception e){MessageBox.Show(e.Message);}finally{stopping=false;}
 }
 static List<string[]> Fetch(int pos,int limit){
  var rows=new List<string[]>();
  var q=new EventLogQuery(logs[pos],PathType.LogName,"*");q.ReverseDirection=true;
  using(var reader=new EventLogReader(q)){
   while(rows.Count<limit){
    using(var ev=reader.ReadEvent()){
     if(ev==null)break;
     rows.Add(new string[]{ev.TimeCreated.HasValue?ev.TimeCreated.Value.ToLocalTime().ToString("yyyy-MM-dd HH:mm:ss"):"—",ev.Id.ToString(),ev.ProviderName??"—",ev.Level.HasValue?ev.Level.Value.ToString():"—",ev.RecordId.ToString()});
    }
   }
  }
  return rows;
 }
 async void RefreshEvents(){
  if(loading || channels.SelectedIndex<0)return;
  loading=true;channels.Enabled=false;
  int i=channels.SelectedIndex;eventsList.Items.Clear();details.Clear();
  logInfo.Text="Pobieranie…";
  try{
   var rows=await Task.Run(()=>Fetch(i,100));
   foreach(var fields in rows)eventsList.Items.Add(new ListViewItem(fields));
   logInfo.Text=labels[i]+"    •    Ostatnie rekordy: "+rows.Count+"    •    Wybierz zdarzenie, aby zobaczyć jego treść lokalnie.";
  }catch(Exception e){
   if(i==3){SecuritySummary();return;}
   logInfo.Text=labels[i]+"    •    Brak odczytu    •    "+e.GetBaseException().GetType().Name;
   details.Text="Dla liczników Security wybierz „Security (UAC)” u góry i sprawdź Okna obserwacji. Pełny opis otworzysz przez „Podgląd Windows (UAC)”.";
  }finally{loading=false;channels.Enabled=true;}
 }
 void Describe(){
  if(eventsList.SelectedItems.Count!=1 || channels.SelectedIndex<0)return;
  var item=eventsList.SelectedItems[0];long rid;
  if(!Int64.TryParse(item.SubItems[4].Text,out rid))return;
  try{
   var q=new EventLogQuery(logs[channels.SelectedIndex],PathType.LogName,"*[System[EventRecordID="+rid+"]]"); 
   using(var reader=new EventLogReader(q))using(var e=reader.ReadEvent()){
    details.Text=(e!=null&&e.Id.ToString()==item.SubItems[1].Text&&e.ProviderName==item.SubItems[2].Text)?(e.FormatDescription()??"Brak opisu dostawcy."):"Zdarzenie niedostępne.";
   }
  }catch{details.Text="Nie udało się pobrać opisu zdarzenia. Użyj Podglądu Windows.";}
 }
 void ButtonFor(FlowLayoutPanel p,string name,Action action){
  var b=new Button{Text=name,AutoSize=true,FlatStyle=FlatStyle.Flat,ForeColor=fg,BackColor=Color.FromArgb(20,48,68),Height=36,Padding=new Padding(5,2,5,2)};
  b.FlatAppearance.BorderColor=Color.FromArgb(50,90,110);b.Click+=(s,e)=>action();p.Controls.Add(b);
 }
 public Tray(bool check){
  testing=check;Build();BindKeys();
  var menu=new ContextMenuStrip();menu.Items.Add("Diagnostyka",null,(s,e)=>GoTo(13));menu.Items.Add("Podręcznik",null,(s,e)=>GoTo(16));
  menu.Items.Add("Historia alertów",null,(s,e)=>GoTo(14));menu.Items.Add("Symuluj alert AI",null,(s,e)=>GoTo(15));menu.Items.Add("Studio • kanały i modelowanie",null,(s,e)=>OpenStudio());
  menu.Items.Add("Pulpit i wykresy",null,(s,e)=>{ToggleView();OpenPage(0);});
  menu.Items.Add("Adaptacja źródeł",null,(s,e)=>{ToggleView();OpenPage(9);});
  menu.Items.Add("Zakres działań",null,(s,e)=>{ToggleView();OpenPage(6);});
  menu.Items.Add("Security (UAC) • włącz / wyłącz",null,(s,e)=>Permission());
  menu.Items.Add("Zdarzenia Windows",null,(s,e)=>{ToggleView();OpenPage(1);});menu.Items.Add("Mitygacje AI",null,(s,e)=>Advice());
  menu.Items.Add("Panel i agenci",null,(s,e)=>{ToggleView();OpenPage(3);});menu.Items.Add("Podgląd Windows",null,(s,e)=>Viewer(false));
  menu.Items.Add("Zabezpieczenia Windows",null,(s,e)=>Open("windowsdefender:"));menu.Items.Add("Uruchom wszystko",null,(s,e)=>StartMonitor());menu.Items.Add("Zatrzymaj monitor",null,(s,e)=>StopMonitor());
  menu.Items.Add("Zakończ wszystko",null,(s,e)=>Shutdown(true));menu.Items.Add("Zamknij tylko ikonę",null,(s,e)=>{if(!ConfirmCaseClose())return;quitting=true;Close();});
  icon.ContextMenuStrip=menu;icon.Icon=Icon;icon.Text="MOON ŁOŚ";icon.DoubleClick+=(s,e)=>ToggleView();icon.BalloonTipClicked+=(s,e)=>Advice();
  FormClosing+=(s,e)=>{if(!quitting&&e.CloseReason==CloseReason.UserClosing){e.Cancel=true;Hide();}};
  FormClosed+=(s,e)=>{timer.Stop();studio.Finish();Detach();if(watch!=null)watch.Dispose();icon.Visible=false;icon.Dispose();};
  Resize+=(s,e)=>{if(WindowState==FormWindowState.Minimized)Hide();};
  if(check)return;Journal.Log("Centrum","Otwarcie");
  icon.Visible=true;icon.Text="MOON ŁOŚ • Centrum";timer.Interval=10000;timer.Tick+=(s,e)=>{AccessStatus();RefreshNotices();Poll();if(Visible)UpdateData("view");};timer.Start();
  Shown+=(s,e)=>{care.Begin();studio.BeginLive();RestoreReader();RefreshNotices();Watch();if(!Running() && !File.Exists(Path.Combine(ReadRun()??root,"DONE")))StartMonitor();Poll();UpdateData("view");};
 }
 [STAThread] static int Main(string[] args){
  Application.EnableVisualStyles();
  Journal.Log("Aplikacja","Start");
  Application.ApplicationExit+=(s,e)=>Journal.Log("Aplikacja","Koniec");
  AppDomain.CurrentDomain.UnhandledException+=(s,e)=>Journal.Log("Aplikacja","Wyjątek",e.ExceptionObject.GetType().Name);
  if(args.Length==1&&args[0]=="--check"){
   using(var v=new Tray(true)){
    if(v.plots.Count!=6||v.pages.Count!=v.labels9.Length)return 7;
    if(v.Text!=ReleaseInfo.WindowTitle||FileVersionInfo.GetVersionInfo(Application.ExecutablePath).FileMajorPart!=ReleaseInfo.Major){File.WriteAllText(FileAt("check9.txt"),"Release title mismatch: "+v.Text);return 13;}
    if(v.icon.ContextMenuStrip.Items.Count<7 || v.channels.Items.Count!=4 || Fetch(0,1).Count!=1)return 2;
    try{int quiet=0;if(Feed.Pace(true,30,5,3,7,false,ref quiet,30,4)!=5)throw new Exception("Tempo");for(int f=1;f<=4;f++)if(Feed.Pace(true,30,5,3,0,false,ref quiet,5,4)!=(f==4?30:5))throw new Exception("Wyciszenie");v.SelfTest();
    string token=Guid.NewGuid().ToString("N");
    using(var first=new EventWaitHandle(false,EventResetMode.ManualReset,stopPrefix+token))
    using(var reader=Attach("1 "+token)){
     first.Dispose();
     using(var rebound=Attach("1 "+token)){
      if(rebound==null||reader.WaitOne(0))throw new Exception("Powrót do sesji");
      rebound.Set();if(!reader.WaitOne(0))throw new Exception("Wycofanie zgody");
     }
    }
    if(Running()&&MonitorId().Split(' ').Length!=2)throw new Exception("Identyfikacja monitora");var testBatch=ReadBatch(120);PaintNotice(v.notice,testBatch);if(testBatch.last==0||v.notice.Width<600)throw new Exception("Test alertu");File.WriteAllText(FileAt("check9.txt"),"version "+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(2)+" / 1 form / "+v.pages.Count+" sections / 6 diagnostic tabs / cases, inspector, Hunter, coverage, WWW and Arena OK");}catch(Exception ex){File.WriteAllText(FileAt("check9.txt"),ex.ToString());return 12;}v.icon.Dispose();
    if(!Verified(root))return 3;
    using(var sub=Subscribe()){sub.Enabled=true;if(!sub.Enabled)return 4;sub.Enabled=false;}
    var sample=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>("{\"latest\":[{\"review\":false}]}");
    if(!(sample["latest"] is System.Collections.ArrayList))return 5;
    return 0;
   }
  }
  bool owner;using(var mutex=new Mutex(true,@"Local\MoonLosMain9",out owner)){
   bool adviceOnly=args.Length>0&&args[0]=="--advice";
   bool modeling=args.Length>0&&args[0]=="--studio";
   using(var security=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosRequest9"))
   using(var graph=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosMap9"))
   using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosShow9"))
   using(var notes=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosAdvice9"))
   using(var probe=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosProbe9"))
   using(var ok=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosReady9"))
   using(var activator=new System.Windows.Forms.Timer{Interval=300}){
    if(args.Length>0&&args[0]=="--probe"){
     if(owner)return 8;
     ok.Reset();probe.Set();return ok.WaitOne(4500)?0:9;
    }
    if(!owner){if(args.Contains("--security"))security.Set();else if(adviceOnly)notes.Set();else if(modeling)graph.Set();else signal.Set();return 0;}
    var app=new Tray(false);
    activator.Tick+=(s,e)=>{
     if(security.WaitOne(0)){app.ToggleView();app.Permission();}
     if(graph.WaitOne(0))app.OpenStudio();
     if(signal.WaitOne(0))app.ToggleView();
     if(notes.WaitOne(0))app.Advice();
     if(probe.WaitOne(0)&&Application.OpenForms.Count==1&&app.Visible&&app.studio.IsReady&&app.icon.Visible&&app.Icon!=null&&app.plots.All(x=>x.data.Count>0)&&app.tables["trace"].Items.Count>0&&app.advice.Text.Contains("Aktualizacja")&&Running())ok.Set();
    };activator.Start();
    if(args.Contains("--security"))app.Shown+=(s,e)=>app.Permission();
    if(modeling)app.Shown+=(s,e)=>app.OpenStudio();
    if(adviceOnly)app.Shown+=(s,e)=>app.Advice();
    Application.Run(app);return 0;
   }
  }
 }
}
