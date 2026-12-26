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
 internal static string EngineFolder(string dir){
  string path=Path.Combine(dir,"engine"+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(3));
  // From 16.0.13 the versioned engine is mandatory; no legacy fallback.
  return path;
 }
 internal static bool Verified(string dir){
  try{
   using(var hash=SHA256.Create()){
    foreach(var pin in Pins.Hashes){
     using(var stream=File.OpenRead(Path.Combine(pin.Key.EndsWith(".py")||pin.Key.EndsWith(".schema.json")?EngineFolder(dir):dir,pin.Key))){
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
 ListView eventsList=new DetailTable();
 ComboBox channels=new Picker();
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
 internal static string ReadRun(){
  var path=FileAt(@"runs\last.txt");
  if(!File.Exists(path)||(File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0||
    (File.GetAttributes(Path.GetDirectoryName(path))&FileAttributes.ReparsePoint)!=0)return null;
  var n=File.ReadAllText(path).Trim();
  if(!System.Text.RegularExpressions.Regex.IsMatch(n,@"^[0-9]{8}T[0-9]{12}Z$"))return null;
  var result=FileAt(Path.Combine("runs",n));
  if(!Directory.Exists(result)||(File.GetAttributes(result)&FileAttributes.ReparsePoint)!=0)return null;
  foreach(string leaf in new[]{"data.sqlite","report.json"}){
   string file=Path.Combine(result,leaf);
   if(File.Exists(file)&&(File.GetAttributes(file)&FileAttributes.ReparsePoint)!=0)return null;
  }
  return result;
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
 internal static bool FinalReportState(string raw,bool stopPresent,bool donePresent){
  try{
   var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(raw);
   string state=Convert.ToString(d["status"]);
   return state=="completed"?donePresent:state=="stopped"&&stopPresent;
  }catch{return false;}
 }
 static bool FinalizedStop(){
  if(Running())return false;
  string run=ReadRun();
  if(run==null)return BeforeFirstTrial()&&File.Exists(FileAt("STOP"));
  return FinalReportState(State(),File.Exists(FileAt("STOP")),File.Exists(Path.Combine(run,"DONE")));
 }
 static bool Fresh(double sample,double report,bool running){
  return running&&sample>=0&&sample<=125&&report>=0&&report<=125;
 }
 static bool LiveState(Dictionary<string,object> d,string sample){
  var now=DateTime.UtcNow;
  return Fresh((now-DateTime.Parse(sample).ToUniversalTime()).TotalSeconds,
   (now-DateTime.Parse((string)d["updated"]).ToUniversalTime()).TotalSeconds,
   (string)d["status"]=="running"&&!File.Exists(FileAt("STOP"))&&Running());
 }
 internal const string FirstTrialHint="Brak pomiarów. Wybierz Więcej → Uruchom wszystko.";
 internal static bool BeforeFirstTrial(){
  try{
   if(!File.Exists(FileAt("STOP"))||Directory.Exists(FileAt("runs")))return false;
   // An inaccessible folder, malformed pointer or orphan history is never a clean start.
   return !Directory.EnumerateFileSystemEntries(root,"runs").Any();
  }catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
 }
 static bool AllowAutomaticStart(){
  if(File.Exists(FileAt("STOP")))return false;
  try{
   string p=ReadRun();
   if(p==null)return !File.Exists(FileAt(@"runs\last.txt"));
   if(File.Exists(Path.Combine(p,"DONE")))return false;
   var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(State());
   return (string)d["status"]=="running";
  }catch{return false;}
 }
 async void Poll(){
  if(polling)return;polling=true;
  try{
   var expectedRun=ReadRun();
   if(expectedRun==null&&BeforeFirstTrial()){
    online=false;studio.PauseFeeds();status.Text=FirstTrialHint;
    icon.Icon=Icon;icon.Text="MOON ŁOŚ • Przed pierwszym pomiarem";prior="";return;
   }
   var raw=await Task.Run(()=>State());
   if(expectedRun==null||expectedRun!=ReadRun())throw new IOException("Zmieniono próbę podczas odczytu.");
   var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(raw);
   var last=((System.Collections.ArrayList)d["latest"]);
   bool paused=File.Exists(FileAt("STOP"))||(string)d["status"]=="stopped";
   bool process=Running();
   bool live=!paused&&!stopping&&(string)d["status"]=="running"&&process;
   var now=DateTime.UtcNow;
   var age=now-DateTime.Parse((string)d["updated"]).ToUniversalTime();
   var ob=last.Count==0?null:(Dictionary<string,object>)last[0];
   var sample=ob==null?-1:(now-DateTime.Parse((string)ob["utc"]).ToUniversalTime()).TotalSeconds;
   online=Fresh(sample,age.TotalSeconds,live);AccessStatus();
   object pendingValue;
   var pending=d.TryGetValue("pending",out pendingValue)?pendingValue as System.Collections.ArrayList:null;
   string pendingText=pending==null||pending.Count==0?"":(live&&Equals(pending[0],d["samples"])?"   ·   Ocena w toku #":"   ·   Bez odpowiedzi #")+pending[0]+(pending.Count>1?" (łącznie "+pending.Count+")":"");
   string times="   ·   Pomiar "+(sample<0?"—":Math.Floor(sample)+" s")+"   ·   Raport "+Math.Floor(age.TotalSeconds)+" s   ·   Widok "+DateTime.Now.ToString("HH:mm:ss");
   times=pendingText+times;
   string signalText="";
   object signalValue;
   if(d.TryGetValue("control_signal",out signalValue)){
    var signal=signalValue as Dictionary<string,object>;
    if(signal!=null&&signal.ContainsKey("headline"))signalText="   ·   "+Convert.ToString(signal["headline"]);
   }
   if(!online){
    studio.PauseFeeds();
    status.Text=(paused?(process?"Wstrzymywanie":"Wstrzymano"):live?"Oczekiwanie na świeży pomiar":process?"Proces działa · raport nieaktywny":"Monitor nieaktywny")+signalText+times;
    icon.Text=paused?"MOON ŁOŚ • Wstrzymano":"MOON ŁOŚ • Brak świeżych danych";return;
   }
   studio.ResumeFeeds();
   var review=(bool)ob["review"];
   string flag=age.TotalSeconds>125?"Brak świeżych danych":review?"Do oceny":"Odczyt działa";
   if(d.ContainsKey("agents")){
    var agents=(Dictionary<string,object>)d["agents"];
    if(agents.ContainsKey("error"))flag="Brak oceny agentów";
    else if(agents.ContainsKey("issues")){
      var issues=(System.Collections.ArrayList)agents["issues"];
      if(issues.Count>0 && age.TotalSeconds<=125){
       var issue=(Dictionary<string,object>)issues[0];flag=issue["channel"]+" • "+(issue.ContainsKey("restored")?"Powrót "+issue["restored"]+"/3":issue["cause"]);
      }
    }
   }
   status.Text=flag+"   ·   #"+d["samples"]+"   ·   Luki "+d["gaps"]+signalText+times;
   icon.Text="ŁOŚ • Centrum • "+flag.Substring(0,Math.Min(43,flag.Length));
   icon.Icon=Icon;
   if(prior!=flag && flag!="Odczyt działa")Say(flag);
   prior=flag;
  }catch{
   online=false;studio.PauseFeeds();status.Text="Monitor zatrzymany lub niedostępny. Dzienniki Windows można przeglądać niezależnie.";
   icon.Icon=Icon;icon.Text="MOON ŁOŚ • bez odczytu";prior="";
  }finally{polling=false;}
 }
 bool CanStart(){try{return !stopping&&!Running()&&(child==null||child.HasExited);}catch{return false;}}
 bool CanPause(){try{return !stopping&&Running();}catch{return false;}}
 void StartMonitor(bool resume=true){
  try{
   if(!Verified(root)){MessageBox.Show("Nie uruchomiono silnika. Brak pliku lub zmiana SHA-256. Przywróć sprawdzoną wersję.");return;}
   if(stopping || Running() || (child!=null&&!child.HasExited)){Say("Monitor jest już uruchomiony.");return;}
   shadow=false;
   string exe=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Python\Python312\pythonw.exe");
   if(!File.Exists(exe)){MessageBox.Show("Wymagany jest lokalny Python 3.12.");return;}
   Journal.Log("Monitor","Żądanie startu");child=Process.Start(new ProcessStartInfo(exe,"-I -S -B monitor3.py --continuous"+(resume?" --resume":"")){UseShellExecute=false,WorkingDirectory=Tray.EngineFolder(root)});
   status.Text="Uruchamianie obserwacji…";
  }catch(Exception e){MessageBox.Show(e.Message);}
 }
 bool stopping=false;
 internal static bool Running(){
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
     if(!FinalizedStop()){
      Journal.Log("Monitor","Brak finalizacji raportu");
      status.Text="Proces pomiarowy nie działa, ale raport nie potwierdza bezpiecznego zatrzymania.";
      MessageBox.Show("Proces pomiarowy zakończył się bez potwierdzonej finalizacji raportu. Historia pozostaje na dysku; sprawdź diagnostykę przed wznowieniem.");
      return;
     }
     Journal.Log("Monitor","Zatrzymany");if(exit){
      // A new edit may have arrived while waiting for the monitor.
      if(HasUnsavedCases()){Show();OpenPage(14);status.Text="Monitor zatrzymany • zapisz szkice przed wyjściem.";return;}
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
 bool told;
 void HiddenHint(){if(!told){Say("Okno ukryte. Dwuklik ikony przywróci widok. Stan pomiaru bez zmian.");told=true;}}
 public Tray(bool check){
  testing=check;Build();BindKeys();Theme("Systemowy");
  var menu=new ContextMenuStrip();
  menu.Items.Add("Otwórz MOON ŁOŚ",null,(s,e)=>ToggleView());
  menu.Items.Add("Pulpit     Ctrl+1",null,(s,e)=>GoTo(0));
  menu.Items.Add("Alerty     Ctrl+2",null,(s,e)=>GoTo(14));
  menu.Items.Add("Zero-Day Hunter",null,(s,e)=>GoTo(HunterPage));
  var views=new ToolStripMenuItem("Analiza");menu.Items.Add(views);
  foreach(int i in new[]{10,1,2,8,9,3,5,6,7,4,11,12,ArenaPage}){
   int page=i;views.DropDownItems.Add(labels9[page],null,(s,e)=>GoTo(page));
  }
  menu.Items.Add("Diagnostyka     F8",null,(s,e)=>GoTo(13));
  menu.Items.Add("Podręcznik     F1",null,(s,e)=>{ToggleView();HelpHere();});
  menu.Items.Add(new ToolStripSeparator());
  var startItem=menu.Items.Add("Uruchom wszystko",null,(s,e)=>StartMonitor());
  var pauseItem=menu.Items.Add("Wstrzymaj pomiar",null,(s,e)=>StopMonitor());
  menu.Items.Add("Security (UAC) • włącz lub wyłącz",null,(s,e)=>Permission());
  var windows=new ToolStripMenuItem("Windows");menu.Items.Add(windows);
  windows.DropDownItems.Add("Podgląd Windows",null,(s,e)=>Viewer(false));
  windows.DropDownItems.Add("Zabezpieczenia Windows",null,(s,e)=>Open("windowsdefender:"));
  menu.Opening+=(s,e)=>{startItem.Enabled=CanStart();pauseItem.Enabled=CanPause();};
  menu.Items.Add(new ToolStripSeparator());
  menu.Items.Add("Zamknij tylko ikonę",null,(s,e)=>{if(!ConfirmCaseClose())return;quitting=true;Close();});
  menu.Items.Add("Zakończ wszystko…",null,(s,e)=>Shutdown(true));
  icon.ContextMenuStrip=menu;icon.Icon=Icon;icon.Text="MOON ŁOŚ";icon.DoubleClick+=(s,e)=>ToggleView();icon.BalloonTipClicked+=(s,e)=>Advice();
  FormClosing+=(s,e)=>{if(!testing&&e.CloseReason!=CloseReason.UserClosing&&HasUnsavedCases()){e.Cancel=true;quitting=false;Show();OpenPage(14);return;}if(!quitting&&e.CloseReason==CloseReason.UserClosing){e.Cancel=true;Hide();HiddenHint();}};
  FormClosed+=(s,e)=>{timer.Stop();studio.Finish();Detach();if(watch!=null)watch.Dispose();icon.Visible=false;icon.Dispose();};
  Resize+=(s,e)=>{if(WindowState==FormWindowState.Minimized){Hide();HiddenHint();}};
  collapse.AccessibleName="Zwiń lub rozwiń nawigację";back.AccessibleName="Wstecz, Alt i lewa strzałka";
  navigationTip.SetToolTip(collapse,"Zwiń lub rozwiń nawigację");navigationTip.SetToolTip(back,"Wstecz   Alt+Lewo");
  Disposed+=(s,e)=>navigationTip.Dispose();
  if(check)return;Journal.Log("Centrum","Otwarcie");
  icon.Visible=true;icon.Text="MOON ŁOŚ • Centrum";timer.Interval=10000;timer.Tick+=(s,e)=>{AccessStatus();RefreshNotices();Poll();if(Visible)UpdateData("view");};timer.Start();
  Shown+=(s,e)=>{care.Begin();studio.BeginLive();if(!File.Exists(FileAt("STOP")))RestoreReader();RefreshNotices();Watch();if(!Running()&&AllowAutomaticStart())StartMonitor(false);Poll();UpdateData("view");};
 }
 // Test a second Windows process without signalling any live profile or launching a sampler.
 static int CheckShell(string marker){
  if(!File.Exists(FileAt("STOP"))||Running()||AllowAutomaticStart()||!Verified(root))return 21;
  Guid id;
  bool second=marker!="1";
  if(second&&!Guid.TryParseExact(marker,"N",out id))return 22;
  string token=second?marker:Guid.NewGuid().ToString("N");
  bool owner;using(var mutex=new Mutex(true,@"Local\MoonLosCheckMain"+token,out owner))
  using(var signal=new EventWaitHandle(false,EventResetMode.AutoReset,@"Local\MoonLosCheckShow"+token)){
   if(second)return !owner&&signal.Set()?0:23;
   if(!owner)return 24;
   var run=ReadRun();bool empty=!File.Exists(FileAt(@"runs\last.txt"));
   if(empty!=(run==null))return 25;
   using(var v=new Tray(true)){
    try{
     v.icon.Visible=true;v.Show();Application.DoEvents();
     if(!v.CanStart()||v.CanPause()||v.Text!=ReleaseInfo.WindowTitle||v.Icon==null||
        Application.OpenForms.Count!=1||!v.icon.Visible)return 26;
     if(empty){
      if(!BeforeFirstTrial())return 33;
      v.Poll();v.UpdateData("view");v.RefreshNotices();v.studio.Reload();v.care.RefreshLog();
      if(v.status.Text!=FirstTrialHint||v.notice.tag.Text!="PRZED PIERWSZYM POMIAREM"||
         !v.count.Text.StartsWith("Brak pomiarów")||!v.care.FirstView||!v.studio.FirstView)return 27;
      for(int j=0;j<v.pages.Count;j++){v.OpenPage(j);Application.DoEvents();}
      v.OpenPage(0);
      if(v.alertInfo.Text!="Brak pomiaru"||!v.hStatus.Text.Contains("Brak pomiaru")||
         v.batch!=null||v.busy||v.checking||v.child!=null)return 34;
     }else if(BeforeFirstTrial())return 35;
     v.Close();Application.DoEvents();
     if(v.IsDisposed||v.Visible||!v.icon.Visible)return 28;
     v.icon.ContextMenuStrip.Items[0].PerformClick();Application.DoEvents();
     if(!v.Visible||Application.OpenForms.Count!=1)return 29;
     v.Hide();
     var info=new ProcessStartInfo(Application.ExecutablePath,"--check"){UseShellExecute=false,WorkingDirectory=root};
     info.EnvironmentVariables["MOON_CHECK_SHELL"]=token;
     using(var child=Process.Start(info)){
      if(!child.WaitForExit(15000)||child.ExitCode!=0||!signal.WaitOne(1500))return 30;
     }
     v.ToggleView();Application.DoEvents();
     var t=Stopwatch.StartNew();
     while((v.busy||v.polling)&&t.ElapsedMilliseconds<20000){Application.DoEvents();Thread.Sleep(10);}
     if(v.busy||v.polling||!v.Visible||Application.OpenForms.Count!=1||v.child!=null||Running()||
       run!=ReadRun()||!File.Exists(FileAt("STOP")))return 31;
     var items=v.icon.ContextMenuStrip.Items;
     items[items.Count-2].PerformClick();Application.DoEvents();
     if(!v.IsDisposed||Application.OpenForms.Count!=0)return 32;
     return 0;
    }finally{v.icon.Dispose();}
   }
  }
 }
 [STAThread] static int Main(string[] args){
  if(args.Length==1&&args[0]=="--check"){
   Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
   AppDomain.CurrentDomain.UnhandledException+=(s,e)=>{try{File.AppendAllText(FileAt("check9.txt"),"\r\nUnhandled: "+e.ExceptionObject+"\r\n");}catch{}};
  }
  Application.EnableVisualStyles();
  Application.SetCompatibleTextRenderingDefault(false);
  Journal.Log("Aplikacja","Start");
  Application.ApplicationExit+=(s,e)=>Journal.Log("Aplikacja","Koniec");
  AppDomain.CurrentDomain.UnhandledException+=(s,e)=>Journal.Log("Aplikacja","Wyjątek",e.ExceptionObject.GetType().Name);
  if(args.Length==1&&args[0]=="--check"){
   string shell=Environment.GetEnvironmentVariable("MOON_CHECK_SHELL");
   if(!String.IsNullOrEmpty(shell))return CheckShell(shell);
   using(var v=new Tray(true)){
    if(v.plots.Count!=6||v.pages.Count!=v.labels9.Length)return 7;
    if(v.Text!=ReleaseInfo.WindowTitle||FileVersionInfo.GetVersionInfo(Application.ExecutablePath).FileMajorPart!=ReleaseInfo.Major){File.WriteAllText(FileAt("check9.txt"),"Release title mismatch: "+v.Text);return 13;}
    if(v.icon.ContextMenuStrip.Items.Count<7 || v.channels.Items.Count!=4 || Fetch(0,1).Count!=1)return 2;
    try{int quiet=0;if(Feed.Pace(true,30,5,3,7,false,ref quiet,30,4)!=5)throw new Exception("Tempo");for(int f=1;f<=4;f++)if(Feed.Pace(true,30,5,3,0,false,ref quiet,5,4)!=(f==4?30:5))throw new Exception("Wyciszenie");v.SelfTest();var now=DateTimeOffset.UtcNow;var rr=new Dictionary<string,object>();var obs=new Dictionary<string,object>{{"schema","moon-observation-r22/1"},{"authority","advisory_only"},{"origin","experimental_unverified"},{"updated",now.ToString("o")},{"bound",1},{"recovered",2},{"hold",3}};rr["observation_r22"]=obs;if(!ObservationAdvice(rr,now).Contains("RECOVERED 2"))throw new Exception("R22 fresh");obs["updated"]=now.AddSeconds(-121).ToString("o");if(ObservationAdvice(rr,now).Contains("RECOVERED 2"))throw new Exception("R22 stale");obs["updated"]=now.ToString("o");obs["bound"]=true;if(ObservationAdvice(rr,now).Contains("RECOVERED 2"))throw new Exception("R22 malformed");if(!ReconstructionAdvice(rr).Contains("HOLD"))throw new Exception("R27 default");var recon=new Dictionary<string,object>{{"schema","moon-reconstruction-r27/1"},{"authority","advisory_only"},{"origin","experimental_unverified"},{"status","RANKED_NOT_ATTRIBUTED"},{"frame_digest",new string('a',64)}};rr["reconstruction_r27"]=recon;if(!ReconstructionAdvice(rr).Contains("Zapisano ranking"))throw new Exception("R27 replay");recon["authority"]="execute";if(ReconstructionAdvice(rr).Contains("Zapisano ranking"))throw new Exception("R27 authority");
    string token=Guid.NewGuid().ToString("N");
    using(var first=new EventWaitHandle(false,EventResetMode.ManualReset,stopPrefix+token))
    using(var reader=Attach("1 "+token)){
     first.Dispose();
     using(var rebound=Attach("1 "+token)){
      if(rebound==null||reader.WaitOne(0))throw new Exception("Powrót do sesji");
      rebound.Set();if(!reader.WaitOne(0))throw new Exception("Wycofanie zgody");
     }
    }
    if(Running()&&MonitorId().Split(' ').Length!=2)throw new Exception("Identyfikacja monitora");var testBatch=ReadBatch(120);PaintNotice(v.notice,testBatch);if(testBatch.last==0||v.notice.Width<600)throw new Exception("Test alertu");File.WriteAllText(FileAt("check9.txt"),"version "+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(3)+" DEV / 1 form / "+v.pages.Count+" sections / 6 diagnostic tabs / cases, inspector, Hunter, coverage OK / "+(Environment.GetEnvironmentVariable("MOON_CHECK_LOCAL_SERVICES")=="1"?"separate checks enabled":"network checks excluded"));}catch(Exception ex){File.WriteAllText(FileAt("check9.txt"),ex.ToString());return 12;}v.icon.Dispose();
    if(!Verified(root))return 3;
    using(var sub=Subscribe()){sub.Enabled=true;if(!sub.Enabled)return 4;sub.Enabled=false;}
    var sample=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>("{\"latest\":[{\"review\":false}]}");
    if(!(sample["latest"] is System.Collections.ArrayList))return 5;
    if(FinalReportState("{\"status\":\"running\"}",true,false)||
       FinalReportState("{\"status\":\"stopped\"}",false,false)||
       FinalReportState("{\"status\":\"completed\"}",false,false)||
       !FinalReportState("{\"status\":\"stopped\"}",true,false)||
       !FinalReportState("{\"status\":\"completed\"}",false,true)||
       FinalReportState("{}",true,true))return 14;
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
