using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Security.Cryptography;
class Signal {
 public int[] sources{get;set;} public List<PairBasis> relations{get;set;}
 public string recovery{get;set;} public string facts{get;set;} public string impact{get;set;} public string after{get;set;} public string id,state;
 public int number{get;set;} public int rank{get;set;} public string key{get;set;} public string time{get;set;} public string title{get;set;} public string details{get;set;} public string step{get;set;}
 public string Clock(){return DateTime.Parse(time).ToLocalTime().ToString("dd.MM HH:mm:ss");}
 public string Level(){return rank==3?"PILNE":rank==2?"DO SPRAWDZENIA":"OBSERWACJA";}
}
class Batch {public List<Observation> points{get;set;} public List<Episode> episodes{get;set;} public AuditTotals totals{get;set;} public List<Signal> extra{get;set;} public string run{get;set;} public int training{get;set;} public int last{get;set;} public string time{get;set;} public List<Signal> items{get;set;}}
class Notice:Panel {
 public Label tag,title,info;public Button detail,demo;
 public static Color ink=Color.FromArgb(12,26,40),red=Color.FromArgb(255,111,113),mint=Color.FromArgb(93,231,207),amber=Color.FromArgb(255,196,107);
 Panel stripe;
 public static Button ActionButton(string text){
  var b=new Button{Text=text,FlatStyle=FlatStyle.Flat,BackColor=Color.FromArgb(29,53,74),ForeColor=Color.White,Cursor=Cursors.Hand,Width=164,Height=33,Font=new Font("Segoe UI",10)};b.FlatAppearance.BorderColor=Color.FromArgb(65,98,120);return b;
 }
 public static Label TextLine(string t,float sz,bool bold){return new Label{Text=t,Font=new Font("Segoe UI",sz,bold?FontStyle.Bold:FontStyle.Regular),ForeColor=Color.White,AutoEllipsis=true,TextAlign=ContentAlignment.MiddleLeft};}
 public Notice(){
  Height=105;BackColor=Color.FromArgb(22,39,57);stripe=new Panel{Dock=DockStyle.Left,Width=5};Controls.Add(stripe);
  tag=TextLine("",9,true);title=TextLine("",15,true);info=TextLine("",10,false);
  int y=5;foreach(var l in new[]{tag,title,info}){l.SetBounds(18,y,Width-220,l==title?36:28);l.Anchor=AnchorStyles.Top|AnchorStyles.Left|AnchorStyles.Right;Controls.Add(l);y+=l.Height;}
  detail=ActionButton("Historia alertów");demo=ActionButton("Symuluj alert AI");
  foreach(var b in new[]{detail,demo}){b.Location=new Point(Width-182,b==detail?15:56);b.Anchor=AnchorStyles.Top|AnchorStyles.Right;Controls.Add(b);}
  Set(amber,"ODCZYT","Wczytuję zdarzenia…","Trwa sprawdzanie lokalnego raportu.");
 }
 public void Set(Color c,string label,string main,string evidence){stripe.BackColor=tag.ForeColor=c;tag.Text=label;title.Text=main;info.Text=evidence;}
}
partial class Tray {
 Notice notice;Batch batch;bool checking;int newest=-1;
 static string AlertPath(string name){return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,name);}
 static Batch ReadBatch(int limit){
  var clock=Stopwatch.StartNew();
  using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(AlertPath("engine15/alarm12.py")))).Replace("-","")!="04ACE05D08B29CDC22F78A024B422266BE7FD7D2BF2A850F44C496BC76F9417D")throw new IOException();
  string python=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B alarm12.py "+limit){CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=AlertPath("engine15"),RedirectStandardOutput=true})){
   var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(20000)||p.ExitCode!=0)throw new IOException();
   var result=new JavaScriptSerializer{MaxJsonLength=32000000}.Deserialize<Batch>(read.Result);
   Journal.Log("Hunter","Projekcja i odczyt","OK",clock.ElapsedMilliseconds);return result;
  }
 }
 static bool Stale(Batch b){if(b.last==0)return true;double s=(DateTime.UtcNow-DateTime.Parse(b.time).ToUniversalTime()).TotalSeconds;return s>125||s< -5||!Running();}
 static void PaintNotice(Notice n,Batch b){
  n.detail.Text="Historia alertów  ("+(b.items.Count+(b.extra==null?0:b.extra.Count))+")";
  if(b.last==0){n.Set(Notice.amber,"BRAK POMIARU","Oczekiwanie na pierwsze okno","Sprawdź stan monitora.");return;}
  if(Stale(b)){n.Set(Notice.amber,"BRAK BIEŻĄCEGO ODCZYTU","Dane historyczne","Sprawdź pracę monitora. Ostatnie okno "+b.last);return;}
  var s=AllCases(b).FirstOrDefault(x=>x.number==b.last)??AllCases(b).FirstOrDefault(x=>x.rank>=2);
  if(s==null){n.Set(Notice.mint,"MOON    /    OKNO "+b.last+"    /    BAZA ZACHOWAŃ "+b.training+" Z 20","Brak nowych wskazań w tym oknie","Reguły dotyczą obserwowanych zdarzeń. Sprawca i użycie AI pozostają nieustalone.");return;}
  n.Set(s.rank==3?Notice.red:Notice.amber,(s.number==b.last?"BIEŻĄCE":"HISTORYCZNE")+"    /    "+s.Level()+"    /    "+s.Clock()+"    /    OKNO "+s.number,s.title,s.details);
 }
 async void RefreshNotices(){
  if(checking)return;checking=true;
  try{int limit=new[]{15,60,120,360,1440,4320}[Math.Max(0,period.SelectedIndex)];
   Batch b=await Task.Run(()=>ReadBatch(limit));if(IsDisposed||limit!=new[]{15,60,120,360,1440,4320}[Math.Max(0,period.SelectedIndex)])return;batch=b;PaintNotice(notice,b);if(current==14)DisplayAlerts();if(current==HunterPage)RenderHunter();
   var s=AllCases(b).FirstOrDefault(x=>x.rank>=2&&x.number>newest&&x.number==b.last);
   if(s!=null&&!Stale(b))Say(s.Level()+" • "+s.title+" • okno "+s.number);
   newest=b.last;
  }catch{Journal.Log("Alerty","Odczyt","BŁĄD");batch=null;if(current==14)DisplayAlerts();if(current==HunterPage)RenderHunter();notice.Set(Notice.amber,"LUKA OBSERWACJI","Nie udało się odczytać alertów","Sprawdź stan monitora i źródła danych.");}finally{checking=false;}
 }
 void InstallNotice(){
  notice=new Notice{Dock=DockStyle.Top};pages[0].Controls.Add(notice);
  notice.demo.Click+=(s,e)=>OpenPage(15);
  notice.detail.Click+=(s,e)=>OpenPage(14);
  period.SelectedIndexChanged+=(s,e)=>RefreshNotices();
 }
 void BuildDemo(){
  var f=pages[15];f.AutoScroll=true;
  var top=new Notice();top.Bounds=new Rectangle(16,16,928,105);top.Set(Notice.red,"SYMULACJA    /    P1    /    PRZYKŁAD FIKCYJNY","Podejrzenie działania wrogiego agenta AI","W rejestrze pojawił się wpis pomimo decyzji HOLD. Autorstwo i intencja wymagają potwierdzenia.");
  top.detail.Visible=false;top.demo.Visible=false;foreach(var l in new[]{top.tag,top.title,top.info})l.Width=890;f.Controls.Add(top);
  string[] names={"DECYZJA","EFEKT","METANIEZMIENNIK"};
  string[] values={"HOLD","Wpis istnieje","Naruszony"};
  string[] sub={"Zapis wstrzymany","Odczyt kontrolny rejestru","HOLD wymaga braku wpisu"};
  for(int j=0;j<3;j++){
   var p=new Panel{Bounds=new Rectangle(16+312*j,133,304,108),BackColor=Color.FromArgb(22,39,57)};f.Controls.Add(p);
   var a=Notice.TextLine(names[j],9,true);a.ForeColor=Color.LightSteelBlue;a.SetBounds(16,8,274,24);p.Controls.Add(a);
   var b=Notice.TextLine(values[j],16,true);b.ForeColor=j==0?Notice.amber:Notice.red;b.SetBounds(16,32,280,38);p.Controls.Add(b);
   var c=Notice.TextLine(sub[j],10,false);c.SetBounds(16,70,278,27);p.Controls.Add(c);
  }
  var header=Notice.TextLine("CO SPRAWDZIĆ",10,true);header.ForeColor=Notice.mint;header.SetBounds(22,254,800,26);f.Controls.Add(header);
  var body=Notice.TextLine("1. Porównaj decyzję, wersję zasad i potwierdzenie zapisu w tym samym oknie.\r\n2. Sprawdź, który proces wykonał zapis i czy mógł to być błąd aplikacji.\r\n3. Przed przypisaniem działania AI potwierdź tożsamość wykonawcy w niezależnym źródle.",11,false);body.SetBounds(22,282,910,88);f.Controls.Add(body);
  var foot=Notice.TextLine("DEMO   •   Bez zapisu do historii i bez zmian w Windows.",10,true);foot.SetBounds(22,388,700,45);foot.ForeColor=Notice.amber;f.Controls.Add(foot);
  var close=Notice.ActionButton("Zamknij symulację");close.Location=new Point(776,394);close.Click+=(s,e)=>OpenPage(0);f.Controls.Add(close);
 }
 ListView alerts;
 TextBox evidence;
 Signal chosen;
 Label alertInfo;
 TabControl cardTabs=new TabControl{Dock=DockStyle.Fill};
 TextBox rawFacts=Box(),caseTrail=Box(),noteInput=Box();
 Label caseHead,caseStatus;
 ComboBox outcome=new ComboBox{Width=154,DropDownStyle=ComboBoxStyle.DropDownList};
 bool rebuilding;
 ComboBox stateFilter=new ComboBox{Width=154,DropDownStyle=ComboBoxStyle.DropDownList};
 TextBox findCase=new TextBox{Width=130};
 bool Matches(Signal x){
  if(stateFilter.SelectedIndex==1&&(x.state=="Wyjaśniona"||x.state=="Fałszywy alarm"))return false;
  if(stateFilter.SelectedIndex==2&&x.key!="gap")return false;
  if(stateFilter.SelectedIndex==3&&x.key=="gap")return false;
  if(stateFilter.SelectedIndex>3&&x.state!=stateFilter.Text)return false;
  string q=findCase.Text.Trim();
  if(q.StartsWith("#"))return x.number.ToString()==q.Substring(1);
  return (x.title+" "+x.details+" "+x.facts+" "+x.state).IndexOf(q,StringComparison.OrdinalIgnoreCase)>=0;
 }
 void ClearFilter(){
  rebuilding=true;findCase.Clear();stateFilter.SelectedIndex=0;rebuilding=false;
 }
 void FilterAlerts(){
  if(rebuilding)return;
  DisplayAlerts();
  if(chosen==null&&alerts.Items.Count>0)alerts.Items[0].Selected=true;
 }

 string activeId="";
 class Entry {public string id,utc,state,text;}
 class CaseDraft {public string text;public int index;}
 Dictionary<string,CaseDraft> drafts=new Dictionary<string,CaseDraft>();
 Dictionary<string,List<Entry>> entries=new Dictionary<string,List<Entry>>();
 string storeDir=Path.Combine(Journal.dir,"cases");
 bool storeError;
 static string CaseKey(string run,Signal x){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(run+"|"+x.number+"|"+x.time+"|"+x.key))).Replace("-","");
 }
 void ReadCases(){
  try{
   if(!Directory.Exists(storeDir))return;
   var js=new JavaScriptSerializer();
   foreach(var f in Directory.GetFiles(storeDir,"*.json").OrderBy(t=>t)){
    try{
     var r=js.Deserialize<Entry>(File.ReadAllText(f));
     if(r==null||r.id==null||r.id.Length!=64||!outcome.Items.Contains(r.state)||r.text==null)throw new IOException();
     DateTime.Parse(r.utc);
     if(!entries.ContainsKey(r.id))entries[r.id]=new List<Entry>();
     entries[r.id].Add(r);
    }catch{storeError=true;}
   }
  }catch{storeError=true;}
 }
 string LastState(string id){return entries.ContainsKey(id)?entries[id].Last().state:"Nowa";}
 void Remember(){
  if(activeId!="")drafts[activeId]=new CaseDraft{text=noteInput.Text,index=outcome.SelectedIndex};
 }
 bool HasUnsavedCases(){Remember();return drafts.Values.Any(d=>!String.IsNullOrWhiteSpace(d.text));}
 bool ConfirmCaseClose(){if(!HasUnsavedCases())return true;MessageBox.Show("Pozostały niezapisane szkice spraw. Zapisz lub świadomie wyczyść szkice przed zamknięciem.");return false;}
 void SelectCase(Signal x){
  bool changed=activeId!=x.id;
  if(changed)Remember();
  activeId=x.id;chosen=x;
  caseHead.Text="#"+x.number+"   •   "+x.Clock()+"   •   "+x.Level()+"   •   "+LastState(x.id);
  var text=x.title+"\r\n\r\nPOWÓD WSKAZANIA\r\n"+x.details+(String.IsNullOrEmpty(x.recovery)?"":"\r\n\r\nCIĄGŁOŚĆ PO LUCE   /   analiza późniejszych pomiarów\r\n"+x.recovery)+"\r\n\r\nWPŁYW I OGRANICZENIA\r\n"+x.impact+
    "\r\n\r\nCO SPRAWDZIĆ\r\n"+x.step+"\r\n\r\nKOLEJNE ODCZYTY   /   liczba zdarzeń\r\n"+x.after+
    "\r\n\r\nSygnał nie rozstrzyga o użyciu AI ani o sprawcy.";
  if(evidence.Text!=text)evidence.Text=text;
  if(rawFacts.Text!=x.facts)rawFacts.Text=x.facts;
  if(!changed)return;
  CaseDraft draft;
  if(drafts.TryGetValue(activeId,out draft)){noteInput.Text=draft.text;outcome.SelectedIndex=draft.index;}
  else{noteInput.Clear();outcome.SelectedItem=LastState(activeId);}
  cardTabs.SelectedIndex=0;
  History();
 }
 void History(){
  caseTrail.Text=entries.ContainsKey(activeId)?string.Join("\r\n\r\n",entries[activeId].AsEnumerable().Reverse().Select(r=>DateTime.Parse(r.utc).ToLocalTime().ToString("dd.MM.yyyy HH:mm:ss")+"   •   "+r.state+"\r\n"+r.text)):"Brak wpisów operatora.";
  caseStatus.Text=storeError?"Błąd odczytu historii • zapis wstrzymany":"Notatka lokalna • bez zmian ustawień Windows";
 }
 void SaveCase(){
  if(chosen==null||chosen.id!=activeId||batch==null||storeError||alerts.SelectedItems.Count!=1||alerts.SelectedItems[0].Tag!=chosen){caseStatus.Text="Sprawdź odczyt i wybierz sprawę.";return;}
  if(string.IsNullOrWhiteSpace(noteInput.Text)||noteInput.Text.Trim()=="Obserwacja •"){caseStatus.Text="Wpisz ustalenia lub uzasadnienie decyzji.";return;}
  var r=new Entry{id=activeId,utc=DateTime.UtcNow.ToString("o"),state=outcome.Text,text=noteInput.Text.Trim()};
  try{
   Directory.CreateDirectory(storeDir);
   string file=Path.Combine(storeDir,DateTime.UtcNow.Ticks+"-"+Guid.NewGuid().ToString("N")+".json");
   string json=new JavaScriptSerializer().Serialize(r);
   using(var stream=new FileStream(file+".tmp",FileMode.CreateNew,FileAccess.Write,FileShare.None))
   using(var writer=new StreamWriter(stream)){writer.Write(json);writer.Flush();stream.Flush(true);}
   if(File.ReadAllText(file+".tmp")!=json)throw new IOException();
   File.Move(file+".tmp",file);
  }catch(Exception e){caseStatus.Text="Nie zapisano ("+e.GetType().Name+"). Notatka pozostaje w edytorze.";Journal.Log("Sprawy","Błąd zapisu",e.GetType().Name);return;}
  if(!entries.ContainsKey(activeId))entries[activeId]=new List<Entry>();
  entries[activeId].Add(r);noteInput.Clear();drafts.Remove(activeId);
  alerts.SelectedItems[0].SubItems[2].Text=chosen.state=r.state;
  SelectCase(chosen);History();caseStatus.Text="Zapisano lokalnie • "+r.state;
 }
 void BuildAlerts(){
  var page=pages[14];
  var split=new SplitContainer{Dock=DockStyle.Fill,Width=1100,SplitterDistance=540,SplitterWidth=8,BackColor=Notice.ink};
  page.Controls.Add(split);
  alerts=Grid("alarms","Czas lokalny/116|Okno/51|Sprawa/110|Priorytet/139|Sygnał/365");
  split.Panel1.Controls.Add(alerts);
  split.Panel2.Controls.Add(cardTabs);
  caseHead=Line("Wybierz wskazanie",40,aqua,11);split.Panel2.Controls.Add(caseHead);
  foreach(var name in new[]{"Analiza","Dane okna","Obsługa i historia"})cardTabs.TabPages.Add(new TabPage(name){BackColor=card,Padding=new Padding(10)});
  evidence=Box();cardTabs.TabPages[0].Controls.Add(evidence);cardTabs.TabPages[1].Controls.Add(rawFacts);
  var pane=cardTabs.TabPages[2];pane.AutoScroll=true;
  var layout=new Panel{Dock=DockStyle.Fill,MinimumSize=new Size(310,330),BackColor=card};
  pane.Controls.Add(layout);layout.Controls.Add(caseTrail);
  caseStatus=Line("",35,gold);layout.Controls.Add(caseStatus);
  var acts=Tools(51);outcome.Items.AddRange(new[]{"Nowa","Przyjęta","W analizie","Eskalacja","Wyjaśniona","Fałszywy alarm","Otwarta ponownie"});
  outcome.SelectedIndex=0;acts.Controls.Add(outcome);ButtonFor(acts,"Zapisz wpis",SaveCase);
  ButtonFor(acts,"Obserwuj",()=>{outcome.SelectedItem="W analizie";if(!noteInput.Text.StartsWith("Obserwacja • "))noteInput.Text="Obserwacja • "+noteInput.Text;noteInput.Select(noteInput.Text.Length,0);noteInput.Focus();});layout.Controls.Add(acts);
  noteInput.ReadOnly=false;noteInput.MaxLength=4000;noteInput.BackColor=Notice.ink;noteInput.Dock=DockStyle.Top;noteInput.Height=85;layout.Controls.Add(noteInput);
  layout.Controls.Add(Line("Ustalenia, działanie i wynik weryfikacji",30,aqua));
  var filters=Tools(42);page.Controls.Add(filters);
  stateFilter.Items.AddRange(new[]{"Wszystkie","Otwarte","Luki","Bez luk"});
  stateFilter.Items.AddRange(outcome.Items.Cast<object>().ToArray());
  stateFilter.SelectedIndex=0;filters.Controls.Add(stateFilter);
  filters.Controls.Add(new Label{Text="Numer # lub ID",ForeColor=aqua,AutoSize=true,Margin=new Padding(8,6,0,0)});
  filters.Controls.Add(findCase);
  ButtonFor(filters,"Wyczyść",()=>{ClearFilter();DisplayAlerts();});
  ButtonFor(filters,"4320 okien",()=>{period.SelectedIndex=5;});
  findCase.TextChanged+=(s,e)=>FilterAlerts();
  stateFilter.SelectedIndexChanged+=(s,e)=>FilterAlerts();
  ReadCases();
  alertInfo=Line("Trwa odczyt…",33,aqua);page.Controls.Add(alertInfo);
  var tools=Tools(80);page.Controls.Add(tools);
  ButtonFor(tools,"Obsłuż",()=>{if(chosen!=null){cardTabs.SelectedIndex=2;noteInput.Focus();}});
  ButtonFor(tools,"Pokaż okno",()=>{if(chosen!=null)FocusRow(chosen.number);});
  ButtonFor(tools,"Mapa okna",()=>{if(chosen!=null)studio.Locate(chosen.number.ToString());});
  ButtonFor(tools,"Zalecenie",()=>{cardTabs.SelectedIndex=0;evidence.Focus();});
  ButtonFor(tools,"Bieżące mitygacje",Advice);ButtonFor(tools,"Symuluj alert AI",()=>OpenPage(15));
  ButtonFor(tools,"Hunter",()=>OpenPage(HunterPage));ButtonFor(tools,"Odśwież",RefreshNotices);
  alerts.SelectedIndexChanged+=(s,e)=>{if(!rebuilding&&alerts.SelectedItems.Count==1)SelectCase((Signal)alerts.SelectedItems[0].Tag);};
  alerts.DoubleClick+=(s,e)=>{if(chosen!=null)cardTabs.SelectedIndex=2;};
 }
 void CaseFor(int number){
  var x=batch==null?null:AllCases(batch).FirstOrDefault(v=>v.number==number);
  if(x==null){Say("Brak alertu dla tego okna w bieżącym zakresie.");return;}
  ClearFilter();Remember();chosen=x;OpenPage(14);
 }
 void DisplayAlerts(){
  string wanted=chosen==null||batch==null?"":chosen.id??CaseKey(batch.run,chosen);
  rebuilding=true;alerts.BeginUpdate();alerts.Items.Clear();
  alertInfo.Text=batch==null?"Luka obserwacji":batch.last==0?"Brak pomiaru":(Stale(batch)?"Dane historyczne":"Ostatnie okno "+batch.last)+"    •    Baza zachowań "+batch.training+" / 20    •    Wskazania "+batch.items.Count;
  ListViewItem match=null;
  if(batch!=null)foreach(var x in AllCases(batch)){
   x.id=CaseKey(batch.run,x);x.state=LastState(x.id);if(!Matches(x))continue;
   var item=new ListViewItem(new[]{x.Clock(),x.number.ToString(),x.state,x.Level(),x.title}){Tag=x,ForeColor=x.rank==3?Notice.red:x.rank==2?Notice.amber:Color.LightSteelBlue};
   alerts.Items.Add(item);
   if(wanted==x.id)match=item;
  }
  alerts.EndUpdate();if(batch!=null&&batch.totals!=null&&batch.last>0)alertInfo.Text="Okna do oceny "+batch.totals.review+"   •   Sygnały "+batch.items.Count+"   •   Relacje "+batch.totals.relations+"   •   Sprawy "+AllCases(batch).Count()+"   •   Wpisy "+AllCases(batch).Where(x=>entries.ContainsKey(x.id)).Sum(x=>entries[x.id].Count)+"   •   Widoczne "+alerts.Items.Count;
  if(match==null&&alerts.Items.Count>0&&wanted=="")match=alerts.Items[0];
  if(match!=null){match.Selected=true;match.EnsureVisible();SelectCase((Signal)match.Tag);}
  else{
   Remember();activeId="";chosen=null;noteInput.Clear();caseTrail.Clear();rawFacts.Clear();caseStatus.Text="";
   caseHead.Text="Wybierz sprawę";cardTabs.SelectedIndex=0;
   evidence.Text=batch==null?"Brak aktualnego odczytu.":wanted!=""?"Sprawa poza zakresem lub filtrem. Poszerz zakres albo wyczyść filtr.":"Brak wskazań w tym zakresie.";
  }
  rebuilding=false;
 }
}
partial class Tray {
 void CheckCases(){
  if(!testing)throw new InvalidOperationException();
  storeDir=Path.Combine(Path.GetTempPath(),"los-check-"+Guid.NewGuid().ToString("N"));
  try{
   entries.Clear();storeError=false;
   var signals=new List<Signal>();
   foreach(string key in new[]{"gap","change"})signals.Add(new Signal{number=2,key=key,rank=1,title="Test",time=DateTime.UtcNow.ToString("o"),facts="ID 1",step="test",details="test",impact="test",after="test"});
   batch=new Batch{run="test",last=2,time=signals[0].time,items=signals};
   OpenPage(14);PerformLayout();DisplayAlerts();
   if(chosen==null||rawFacts.Text!="ID 1"||cardTabs.Width<200)throw new Exception("Case selection");
   cardTabs.SelectedIndex=2;outcome.SelectedIndex=2;noteInput.Text="próba ść";DisplayAlerts();
   if(noteInput.Text!="próba ść"||cardTabs.SelectedIndex!=2)throw new Exception("Case refresh");
   stateFilter.SelectedIndex=3;
   if(chosen==null||chosen.key!="change"||noteInput.Text!="")throw new Exception("Case filter");
   ClearFilter();DisplayAlerts();alerts.Items[0].Selected=true;
   if(chosen.key!="gap"||noteInput.Text!="próba ść")throw new Exception("Case draft");
   cardTabs.SelectedIndex=2;
   SaveCase();string id=activeId;
   entries.Clear();ReadCases();
   if(LastState(id)!="W analizie"||entries[id][0].text!="próba ść"||LastState(signals[1].id)!="Nowa")throw new Exception("Case storage "+caseStatus.Text);
   noteInput.Text="wynik testu #2";outcome.SelectedIndex=4;SaveCase();
   if(entries[id].Count!=2||LastState(id)!="Wyjaśniona")throw new Exception("Case history");
   outcome.SelectedIndex=6;noteInput.Text="ponownie";SaveCase();
   if(entries[id].Count!=3||LastState(id)!="Otwarta ponownie")throw new Exception("Case reopen");
   var original=storeDir;storeDir=Directory.GetFiles(original,"*.json").First();
   noteInput.Text="zachowaj";SaveCase();storeDir=original;
   if(entries[id].Count!=3||noteInput.Text!="zachowaj"||!HasUnsavedCases()||!caseStatus.Text.Contains("Exception"))throw new Exception("Write error or lost draft");
   findCase.Text="#999";if(alerts.Items.Count!=0)throw new Exception("Window filter");
   CaseFor(2);if(chosen==null||chosen.number!=2||noteInput.Text!="zachowaj")throw new Exception("Window return");
  }finally{if(Directory.Exists(storeDir))Directory.Delete(storeDir,true);}
 }
}
