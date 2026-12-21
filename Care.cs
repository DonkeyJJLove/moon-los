using System;
using System.IO;
using System.Text;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Threading.Tasks;
using System.Linq;
using System.Security.Cryptography;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;
// Two paths in one UI process. Producer advances before disk I/O. Consumer
// acknowledges only the exact bytes it reread. Never infer a Windows permission.
sealed class PublicationTrack {
 internal sealed class Ticket {
  public string run,kind;
  public long number,generation;
  public DateTime time;
 }
 long asked,ack,generation;
 string trial,stage;
 DateTime last,first;
 bool interrupted;
 public static bool Relevant(string area,string kind){
  return (area=="Security"&&(kind=="Żądanie UAC"||kind=="Czytnik gotowy"||kind=="Zakończenie odczytu"||
       kind=="Utrata połączenia"||kind=="Ponowne połączenie"||kind=="Połączenie"))||
   (area=="Monitor"&&(kind=="Żądanie startu"||kind=="Żądanie zatrzymania"||kind=="Zatrzymany"));
 }
 readonly object mutex=new object();
 public Ticket Reserve(string run,string kind,DateTime t){
  lock(mutex){
   if(run!=trial||asked==0||asked>=10000||t<last||t-first>TimeSpan.FromDays(7)){
    trial=run;generation++;asked=ack=0;first=t;interrupted=false;stage=null;
   }
   if(asked!=ack||asked>0&&t<last)interrupted=true;
   last=t;
   return new Ticket{number=++asked,generation=generation,time=t,kind=kind,run=run};
  }
 }
 public void Received(Ticket t,DateTime available){
  lock(mutex){
   if(t.generation!=generation||t.run!=trial||t.number!=asked||t.number!=ack+1||
      available<t.time||available-t.time>TimeSpan.FromSeconds(90)){interrupted=true;return;}
   ack=t.number;last=available;
   switch(t.kind){
    case "Żądanie UAC":stage="oczekiwanie na odpowiedź";break;
    case "Czytnik gotowy":stage=stage=="oczekiwanie na odpowiedź"?"potwierdzono gotowość":null;break;
    case "Ponowne połączenie":stage="wznowiono połączenie";break;
    case "Utrata połączenia":case "Połączenie":stage="brak potwierdzenia połączenia";break;
    case "Żądanie zatrzymania":stage="trwa zatrzymywanie";break;
    case "Żądanie startu":stage="żądanie uruchomienia";break;
    default:stage="koniec odczytu";break;
   }
  }
 }
 public string Describe(string run,DateTime now){
  lock(mutex){
   if(String.IsNullOrEmpty(run)||run!=trial||asked==0||now<last||now-last>TimeSpan.FromHours(72))
    return "nieustalone • brak ważnego potwierdzenia sesji";
   if(interrupted||ack!=asked||stage==null)return "nieustalone • przerwa lub niepotwierdzony zapis";
   return stage+" • ostatni potwierdzony zapis "+ack+" z "+asked+" • "+last.ToLocalTime().ToString("HH:mm:ss");
  }
 }
 public static void Check(){
  var tracker=new PublicationTrack();var t=DateTime.UtcNow;
  var request=tracker.Reserve("s","Żądanie UAC",t);
  tracker.Received(request,t);
  var ready=tracker.Reserve("s","Czytnik gotowy",t.AddSeconds(1));
  if(!tracker.Describe("s",t.AddSeconds(2)).StartsWith("nieustalone"))throw new Exception("Uncommitted marker");
  tracker.Received(ready,t.AddSeconds(2));
  if(!tracker.Describe("s",t.AddSeconds(3)).StartsWith("potwierdzono")||
     !tracker.Describe("other",t.AddSeconds(3)).StartsWith("nieustalone")||
     !tracker.Describe("s",t.AddHours(73)).StartsWith("nieustalone"))throw new Exception("Marker scope");
  tracker.Reserve("s","Żądanie zatrzymania",t.AddSeconds(4));
  tracker.Reserve("s","Zakończenie odczytu",t.AddSeconds(5));
  var stop=tracker.Reserve("s","Zatrzymany",t.AddSeconds(6));tracker.Received(stop,t.AddSeconds(7));
  if(!tracker.Describe("s",t.AddSeconds(8)).StartsWith("nieustalone"))throw new Exception("Missing suffix");
 }
}
static class Journal {
 static readonly PublicationTrack track=new PublicationTrack();
 static readonly bool measure=Environment.GetEnvironmentVariable("MOON_OBSERVER_CHECK")=="1";
 public static void CheckPublication(){
  if(!test||!measure)return;
  Log("Security","Żądanie UAC");
  Log("Security","Czytnik gotowy");
  if(!Observation().Contains("potwierdzono gotowość"))throw new Exception("Journal confirmation");
  Log("Security","Zakończenie odczytu");
  if(!Observation().Contains("koniec odczytu"))throw new Exception("Journal final marker");
 }
 public static string Observation(){
  if(!measure)return "";
  try{return "Ślad tej sesji • "+track.Describe(Path.GetFileName(Tray.ReadRun()),DateTime.UtcNow)+
    "\r\nPotwierdzenie wpisu aplikacji. Pełność Security sprawdź w konkretnym oknie.\r\n\r\n";}
  catch{return "Ślad sesji nieustalony.\r\n";}
 }
 static void AppendConfirmed(string f,string line,PublicationTrack.Ticket ticket){
  byte[] bytes=Encoding.UTF8.GetBytes(line);
  using(var stream=new FileStream(f,FileMode.OpenOrCreate,FileAccess.ReadWrite,FileShare.Read)){
   long pos=stream.Seek(0,SeekOrigin.End);
   stream.Write(bytes,0,bytes.Length);stream.Flush(true);
   using(var reader=new FileStream(f,FileMode.Open,FileAccess.Read,FileShare.ReadWrite)){
    reader.Position=pos;
    var check=new byte[bytes.Length];int n=0;
    while(n<bytes.Length){
     int read=reader.Read(check,n,bytes.Length-n);
     if(read==0)throw new EndOfStreamException();n+=read;
    }
    if(!check.SequenceEqual(bytes))throw new IOException("Nie potwierdzono wpisu.");
   }
  }
  track.Received(ticket,DateTime.UtcNow);
 }
 public static string root=AppDomain.CurrentDomain.BaseDirectory,dir=Path.Combine(root,"diagnostics");
 static string session=Guid.NewGuid().ToString("N").Substring(0,12);
 public static bool failed;
 public static bool test=Environment.GetCommandLineArgs().Contains("--check");
 public static void Log(string area,string kind,string code="OK",long ms=0){
  try{
   PublicationTrack.Ticket ticket=null;
   if(measure&&PublicationTrack.Relevant(area,kind)){
    string run=null;
    try{run=Path.GetFileName(Tray.ReadRun());}catch{failed=true;}
    ticket=track.Reserve(run,kind,DateTime.UtcNow);
   }
   Directory.CreateDirectory(dir);
   using(var gate=new System.Threading.Mutex(false,@"Local\MoonLosCareLog8")){
    bool own=false;try{
     try{own=gate.WaitOne(1200);}catch(System.Threading.AbandonedMutexException){own=true;}
     if(!own){failed=true;return;}
     string f=Path.Combine(dir,test?"tests.jsonl":"app.jsonl");
     if(File.Exists(f)&&new FileInfo(f).Length>=2097152){
      for(int i=3;i>0;i--){
       string src=i==1?f:f+"."+(i-1),dest=f+"."+i;
       if(File.Exists(src)){if(File.Exists(dest))File.Delete(dest);File.Move(src,dest);}
      }
     }
     var data=new{utc=DateTime.UtcNow.ToString("o"),session=session,version=ReleaseInfo.Major,ui=typeof(ReleaseInfo).Assembly.GetName().Version.ToString(3),area=area,kind=kind,code=code,ms=ms};
     string line=new JavaScriptSerializer().Serialize(data)+Environment.NewLine;
     if(ticket==null)File.AppendAllText(f,line,new UTF8Encoding(false));
     else AppendConfirmed(f,line,ticket);
    }finally{if(own)gate.ReleaseMutex();}
   }
  }catch{failed=true;}
 }
 public static string Python(){
  var overridePath=test?Environment.GetEnvironmentVariable("MOON_CHECK_PYTHON"):null;
  if(!String.IsNullOrEmpty(overridePath)&&Path.IsPathRooted(overridePath)&&File.Exists(overridePath))return overridePath;
  return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Python\Python312\python.exe");
 }
 public static bool Match(string path,string digest){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","")==digest;
 }
 public static D Collect(){
  var watch=Stopwatch.StartNew();
  if(!Tray.Verified(root)||!Match(Path.Combine(Tray.EngineFolder(root),"health10.py"),"3D74122D4D7DD1579CA083EEA10FC9E95E2A6E686D990AABC32BEEC2722D9668"))throw new InvalidDataException();
  string python=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B health10.py"+(test?" --check":Tray.Running()?" --active":"")){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=Tray.EngineFolder(root),RedirectStandardOutput=true})){
   var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(25000))throw new TimeoutException();if(p.ExitCode!=0)throw new IOException();
   D data=new JavaScriptSerializer{MaxJsonLength=32000000}.Deserialize<D>(read.Result);
   Log("Diagnostyka","Odczyt historii","OK",watch.ElapsedMilliseconds);return data;
  }
 }
 public static A Entries(){
  var a=new A();var js=new JavaScriptSerializer();
  string f=Path.Combine(dir,test?"tests.jsonl":"app.jsonl");
  if(File.Exists(f))using(var stream=new FileStream(f,FileMode.Open,FileAccess.Read,FileShare.ReadWrite|FileShare.Delete))using(var r=new StreamReader(stream)){
   string line;while((line=r.ReadLine())!=null)try{
    var d=js.Deserialize<D>(line);a.Add(new A{d["utc"],d["area"],d["kind"],d["code"],d["ms"],d["session"]});
   }catch{a.Add(new A{"—","Format","Nieczytelny rekord","BŁĄD",0,"—"});}
  }
  a.Reverse();return new A(a.Cast<object>().Take(1500).ToArray());
 }
}
partial class Care:UserControl{
 static Color bg=Color.FromArgb(11,23,35),card=Color.FromArgb(22,39,57),mint=Color.Turquoise,gold=Color.FromArgb(255,195,102);
 public void Go(int index){tabs.SelectedIndex=index;RefreshLog();}
 public void Begin(){RefreshLog();timer.Start();}
 TabControl tabs=new SheetTabs{Dock=DockStyle.Fill};
 Label bar=new Label{Dock=DockStyle.Top,Height=50,TextAlign=ContentAlignment.MiddleLeft,ForeColor=mint,Font=new Font("Segoe UI",13,FontStyle.Bold)};
 TextBox notes=Box(),guide=Box(),search=new TextBox{Width=215};
 ComboBox level=new Picker{DropDownStyle=ComboBoxStyle.DropDownList,Width=120};
 Label progress=new Label{Dock=DockStyle.Top,Height=46,ForeColor=mint,Font=new Font("Segoe UI",11,FontStyle.Bold),TextAlign=ContentAlignment.MiddleLeft};
 ListView periods,timings;
 void Evolution(D d){
  progress.Text=(string)d["progress"];
  Fill(periods,(A)d["periods"]);Fill(timings,(A)d["timings"]);
 }
 ListView stats,events,feeds,app;A data=new A();
 Timer timer=new Timer{Interval=60000};bool busy;
 static TextBox Box(){return new TextBox{Dock=DockStyle.Fill,Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Font=new Font("Segoe UI",11),BackColor=card,ForeColor=Color.White,BorderStyle=BorderStyle.None};}
 static ListView Table(params string[] cols){var l=new DetailTable{Dock=DockStyle.Fill,View=View.Details,FullRowSelect=true,HideSelection=false,BackColor=card,ForeColor=Color.White,BorderStyle=BorderStyle.None};foreach(var c in cols){var v=c.Split('|');l.Columns.Add(v[0],int.Parse(v[1]));}return l;}
 static void Fill(ListView l,A rows){
  int idx=l.Items.Count>0&&l.TopItem!=null?l.TopItem.Index:0;
  l.BeginUpdate();l.Items.Clear();
  foreach(A a in rows){var r=a.Cast<object>().Select(x=>Convert.ToString(x)).ToArray();if(r.Length>0&&r[0].Length>18&&r[0].Contains("T")){DateTime t;if(DateTime.TryParse(r[0],out t))r[0]=t.ToLocalTime().ToString("dd.MM HH:mm:ss");}
   var item=new ListViewItem(r);
   if(r.Any(x=>x=="BŁĄD"||x.EndsWith("Exception")))item.ForeColor=Skin.Bad;
   else if(r.Any(x=>x=="LUKA"||x=="UWAGA"||x=="NIEAKTUALNE"||x=="DO OCENY"))item.ForeColor=gold;
   l.Items.Add(item);
  }l.EndUpdate();if(idx>0&&l.Items.Count>idx)l.TopItem=l.Items[idx];
 }
 void Filter(){Fill(events,new A(data.Cast<A>().Where(x=>(level.SelectedIndex<=0||x[3].ToString()==level.Text)&&String.Join(" ",x.Cast<object>()).IndexOf(search.Text,StringComparison.CurrentCultureIgnoreCase)>=0).ToArray()));}
 internal bool FirstView {get{return !busy&&bar.Text==Tray.FirstTrialHint;}}
 public async void RefreshLog(){
  if(busy)return;busy=true;
  try{
   if(Tray.BeforeFirstTrial()){
    bar.ForeColor=Journal.failed?gold:mint;bar.Text=Journal.failed?"Błąd dziennika aplikacji":Tray.FirstTrialHint;
    notes.Text="Dziennik pomiarów i porównania będą dostępne po pierwszym odczycie. Historię otwarć znajdziesz na karcie Działanie aplikacji.";
    progress.Text="Brak pomiarów do porównania.";Fill(app,Journal.Entries());return;
   }
   var d=await Task.Run(()=>Journal.Collect());if(IsDisposed)return;
   Evolution(d);data=(A)d["events"];Filter();Fill(stats,(A)d["summary"]);Fill(feeds,(A)d["feeds"]);
   notes.Text=Journal.Observation()+string.Join("\r\n\r\n",((A)d["notes"]).Cast<string>().Select(t=>"•  "+t));
   bar.ForeColor=d["status"].ToString()=="BIEŻĄCE"&&!Journal.failed?mint:gold;
   bar.Text="MOON ŁOŚ    /    "+d["status"]+"    •    Okno "+d["last"]+"    •    Wiek "+d["age"]+" s    •    Odświeżono "+DateTime.Now.ToString("HH:mm:ss")+(Journal.failed?"    •    Błąd dziennika":"");
   Fill(app,Journal.Entries());
  }catch(Exception e){Journal.Log("Diagnostyka","Odczyt",e.GetType().Name);bar.ForeColor=gold;bar.Text="Brak aktualizacji • "+e.GetType().Name+" • poprzednie dane mogą być nieaktualne";}finally{busy=false;}
 }
 ListBox chapters;
 public void HelpFor(string topic){
  tabs.SelectedIndex=4;
  int i=chapters.FindString(topic);chapters.SelectedIndex=-1;
  if(chapters.Items.Count>0)chapters.SelectedIndex=i<0?0:i;
  if(Journal.test&&(i<0||!guide.SelectedText.StartsWith("## "+topic)))throw new Exception("Brak tematu F1 "+topic);
  guide.Focus();
 }
 public Care(){
  Dock=DockStyle.Fill;BackColor=bg;ForeColor=Color.White;
  Controls.Add(tabs);Controls.Add(bar);
  var menu=new MenuStrip{BackColor=card,ForeColor=Color.White,Dock=DockStyle.Top};Controls.Add(menu);
  menu.Items.Add("Odśwież   F5",null,(s,e)=>RefreshLog());
  menu.Items.Add("Otwórz folder logów",null,(s,e)=>{Directory.CreateDirectory(Journal.dir);Process.Start("explorer.exe","\""+Journal.dir+"\"");});
  menu.Items.Add("Podręcznik   F1",null,(s,e)=>tabs.SelectedIndex=4);
  foreach(string n in new[]{"Stan i wnioski","Dziennik pomiarów","Adaptacja","Działanie aplikacji","Podręcznik","Ewolucja"})tabs.TabPages.Add(new TabPage(n){BackColor=bg,Padding=new Padding(11)});
  periods=Table("Zakres / segment |360","Okna|66","4 kanały|107","Obie oceny|110","Zgodne pary|116","Trafne obie¹|115","Luka²|70","Wskazania|103");
  timings=Table("Zakres / segment |360","Model / ID|220","Odpowiedzi|115","Reguła|99","Laboratorium|126","Czasy|68","p50 ms|81","p95 ms|81","p99 ms|81");
  var split=new SplitContainer{Dock=DockStyle.Fill,Orientation=Orientation.Horizontal,Height=510,SplitterDistance=194,SplitterWidth=7,BackColor=bg};
  split.Panel1.Controls.Add(periods);split.Panel2.Controls.Add(timings);
  var hint=new Label{Dock=DockStyle.Bottom,Height=70,ForeColor=Color.LightSteelBlue,Text="¹ Obie oceny zgodne z regułą w pełnych oknach.    ² Obie oceny potwierdziły brak danych.\r\nWskazania to okna z priorytetem > 0. Czasy obejmują ocenę hosta i próbę laboratoryjną.\r\nZakresy kroczące od teraz lub terminu próby; pełne godziny UTC oraz segmenty projekcji, ID, dostępu i kadencji. F1: opis miar."};
  tabs.TabPages[5].Controls.Add(split);tabs.TabPages[5].Controls.Add(progress);tabs.TabPages[5].Controls.Add(hint);
  stats=Table("Obszar|185","Ostatnio|163","Ostatnie 20|158","Cała próba|148","p95 całej próby|170");stats.Height=205;stats.Dock=DockStyle.Top;
  tabs.TabPages[0].Controls.Add(notes);tabs.TabPages[0].Controls.Add(stats);
  events=Table("Czas lokalny|146","Okno|69","Źródło|126","Stan|90","Pomiar|225","Szczegóły|400");tabs.TabPages[1].Controls.Add(events);
  var filters=new FlowLayoutPanel{Height=42,Dock=DockStyle.Top};level.Items.AddRange(new[]{"Wszystko","BŁĄD","LUKA","UWAGA","OK"});level.SelectedIndex=0;
  filters.Controls.Add(level);filters.Controls.Add(search);filters.Controls.Add(new Label{Text="Szukaj po źródle, oknie lub wyniku",AutoSize=true,Margin=new Padding(8,6,0,0)});tabs.TabPages[1].Controls.Add(filters);search.TextChanged+=(s,e)=>Filter();level.SelectedIndexChanged+=(s,e)=>Filter();
  feeds=Table("Źródło|320","W próbie ≤500|145","Zmiany tempa|130","Braki|85","Odstęp|85","Ostatni odczyt UTC|185","Symulacja na tych samych danych 3 → 4 (5/30 s) |450");tabs.TabPages[2].Controls.Add(feeds);
  app=Table("Czas lokalny|148","Moduł|155","Operacja|235","Wynik|205","Czas ms|87","Sesja|145");tabs.TabPages[3].Controls.Add(app);
  var paper=new Panel{Dock=DockStyle.Fill,Padding=new Padding(16,12,16,12),BackColor=card};
  paper.Controls.Add(guide);tabs.TabPages[4].Controls.Add(paper);
  chapters=new ListBox{Dock=DockStyle.Left,Width=255,BackColor=bg,ForeColor=Color.White,Font=new Font("Segoe UI",10),BorderStyle=BorderStyle.None,IntegralHeight=false,HorizontalScrollbar=true};
  tabs.TabPages[4].Controls.Add(chapters);
  paper.Resize+=(s,e)=>{int pad=Math.Max(12,(paper.Width-830)/2);paper.Padding=new Padding(pad,12,pad,12);};
  var find=new TextBox{Width=215};var tools=new FlowLayoutPanel{Height=43,Dock=DockStyle.Top};
  var next=new Button{Text="Znajdź dalej",AutoSize=true,FlatStyle=FlatStyle.Flat};
  next.Click+=(s,e)=>{if(find.Text.Length==0)return;int n=guide.Text.IndexOf(find.Text,guide.SelectionStart+guide.SelectionLength,StringComparison.CurrentCultureIgnoreCase);if(n<0)n=guide.Text.IndexOf(find.Text,StringComparison.CurrentCultureIgnoreCase);if(n>=0){guide.Focus();guide.Select(n,find.Text.Length);guide.ScrollToCaret();}else MessageBox.Show("Brak wyników.");};
  tools.Controls.Add(find);tools.Controls.Add(next);tabs.TabPages[4].Controls.Add(tools);
  guide.Text=File.ReadAllText(Path.Combine(Journal.root,"PODRECZNIK.txt"),Encoding.UTF8).Replace("\r","").Replace("\n","\r\n");
  var headings=guide.Lines.Where(x=>x.StartsWith("## ")).ToList();
  foreach(var title in headings)chapters.Items.Add(title.Substring(3));
  chapters.SelectedIndexChanged+=(s,e)=>{if(chapters.SelectedIndex<0)return;int n=guide.Text.IndexOf(headings[chapters.SelectedIndex],StringComparison.Ordinal);if(n>=0){guide.Select(guide.TextLength,0);guide.ScrollToCaret();guide.Select(n,headings[chapters.SelectedIndex].Length);guide.ScrollToCaret();}};
  if(headings.Count>0)chapters.SelectedIndex=0;
  timer.Tick+=(s,e)=>RefreshLog();Disposed+=(s,e)=>timer.Dispose();
 }
 public void Verify(){
  var d=Journal.Collect();Evolution(d);data=(A)d["events"];Filter();Fill(stats,(A)d["summary"]);Fill(feeds,(A)d["feeds"]);Fill(app,Journal.Entries());
  if(events.Items.Count<1||stats.Items.Count!=6||guide.Text.Length<1000||tabs.TabCount!=6||periods.Items.Count<9||timings.Items.Count!=2*periods.Items.Count)throw new Exception("Test diagnostyki");
  for(int i=0;i<6;i++){tabs.SelectedIndex=i;PerformLayout();}tabs.SelectedIndex=0;
 }
}
