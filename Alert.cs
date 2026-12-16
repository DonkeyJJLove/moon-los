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
 public Label tag,title,info;public Button detail;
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
  detail=ActionButton("Historia alertów");
  detail.Location=new Point(Width-182,(Height-detail.Height)/2);
  detail.Anchor=AnchorStyles.Top|AnchorStyles.Right;Controls.Add(detail);
  Set(amber,"ODCZYT","Wczytuję zdarzenia…","Trwa sprawdzanie lokalnego raportu.");
 }
 public void Set(Color c,string label,string main,string evidence){stripe.BackColor=tag.ForeColor=c;tag.Text=label;title.Text=main;info.Text=evidence;}
}
partial class Tray {
 Notice notice;Batch batch;bool checking,moreNotices;int newest=-1;
 static string AlertPath(string name){return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,name);}
 bool shadow;
 static Batch ReadBatch(int limit,bool explore=false){
  var clock=Stopwatch.StartNew();
  if(!Verified(root))throw new IOException("Nie potwierdzono sum pakietu.");
  using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(AlertPath("engine16/alarm12.py")))).Replace("-","")!="CC8F02F21FB38C436434B22A9B930615E5806D013D8C449F0630F3C3941A4875")throw new IOException();
  string python=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B alarm12.py "+limit+(explore?" --shadow":"")){CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=AlertPath("engine16"),RedirectStandardOutput=true})){
   var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(20000)||p.ExitCode!=0)throw new IOException();
   var result=new JavaScriptSerializer{MaxJsonLength=32000000}.Deserialize<Batch>(read.Result);
   Journal.Log("Hunter","Projekcja i odczyt","OK",clock.ElapsedMilliseconds);return result;
  }
 }
 static bool Stale(Batch b){
  if(b.last==0||File.Exists(FileAt("STOP")))return true;
  try{
   var d=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(State());
   return !LiveState(d,b.time)||b.run!=Path.GetFileName(ReadRun())||(int)d["samples"]!=b.last;
  }catch{return true;}
 }
 static void PaintNotice(Notice n,Batch b){
  n.detail.Text="Historia alertów  ("+(b.items.Count+(b.extra==null?0:b.extra.Count))+")";
  if(b.last==0){n.Set(Notice.amber,"BRAK POMIARU","Oczekiwanie na pierwsze okno","Sprawdź stan monitora.");return;}
  if(Stale(b)){n.Set(Notice.amber,"BRAK BIEŻĄCEGO ODCZYTU","Dane historyczne","Sprawdź pracę monitora. Ostatnie okno "+b.last);return;}
  var s=AllCases(b).FirstOrDefault(x=>x.number==b.last)??AllCases(b).FirstOrDefault(x=>x.rank>=2);
  if(s==null){n.Set(Notice.mint,"MOON    /    OKNO "+b.last+"    /    BAZA ZACHOWAŃ "+b.training+" Z 20","Brak nowych wskazań w tym oknie","Reguły dotyczą obserwowanych zdarzeń. Sprawca i użycie AI pozostają nieustalone.");return;}
  n.Set(s.rank==3?Notice.red:Notice.amber,(s.number==b.last?"BIEŻĄCE":"HISTORYCZNE")+"    /    "+s.Level()+"    /    "+s.Clock()+"    /    OKNO "+s.number,s.title,s.details);
 }
 int noticeVersion;
 async void RefreshNotices(){
  int generation=++noticeVersion;
  if(checking){moreNotices=true;return;}checking=true;
  try{int limit=new[]{15,60,120,360,1440,4320}[Math.Max(0,period.SelectedIndex)];
   if(batch==null&&BeforeFirstTrial()){
    notice.Set(Notice.mint,"PRZED PIERWSZYM POMIAREM","Rozpocznij nową próbę","Wybierz Więcej → Uruchom wszystko. Pierwsze okno obejmuje także wcześniejsze 30 minut.");
    if(current==14)DisplayAlerts();if(current==HunterPage)RenderHunter();return;
   }
   bool research=shadow&&File.Exists(FileAt("STOP"))&&!Running();if(shadow&&!research)shadow=false;Batch b=await Task.Run(()=>ReadBatch(limit,research));if(IsDisposed||generation!=noticeVersion||research!=shadow||limit!=new[]{15,60,120,360,1440,4320}[Math.Max(0,period.SelectedIndex)])return;if(b.run!=Path.GetFileName(ReadRun()))throw new IOException("Zmieniona próba");batch=b;PaintNotice(notice,b);if(current==14)DisplayAlerts();if(current==HunterPage)RenderHunter();
   var s=AllCases(b).FirstOrDefault(x=>x.rank>=2&&x.number>newest&&x.number==b.last);
   if(s!=null&&!Stale(b))Say(s.Level()+" • "+s.title+" • okno "+s.number);
   newest=b.last;
  }catch{if(generation!=noticeVersion||IsDisposed)return;Remember();Journal.Log("Alerty","Odczyt","BŁĄD");batch=null;if(current==14)DisplayAlerts();if(current==HunterPage)RenderHunter();notice.Set(Notice.amber,"LUKA OBSERWACJI","Nie udało się odczytać alertów","Sprawdź stan monitora i źródła danych.");}finally{checking=false;if(moreNotices&&!IsDisposed){moreNotices=false;RefreshNotices();}}
 }
 void InstallNotice(){
  notice=new Notice{Dock=DockStyle.Top};pages[0].Controls.Add(notice);
  notice.detail.Click+=(s,e)=>OpenPage(14);
  period.SelectedIndexChanged+=(s,e)=>RefreshNotices();
 }
 ListView alerts;
 TextBox evidence;
 Signal chosen;
 Label alertInfo;
 TabControl cardTabs=new SheetTabs{Dock=DockStyle.Fill};
 TextBox rawFacts=Box(),caseTrail=Box(),noteInput=Box();
 Label caseHead,caseStatus;
 ComboBox outcome=new Picker{Width=154,DropDownStyle=ComboBoxStyle.DropDownList};
 bool rebuilding,requireChoice;
 ComboBox stateFilter=new Picker{Width=154,DropDownStyle=ComboBoxStyle.DropDownList};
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
  requireChoice=false;DisplayAlerts();
  if(chosen==null&&alerts.Items.Count>0)alerts.Items[0].Selected=true;
 }

 string activeId="";
 Dictionary<string,CaseDraft> drafts=new Dictionary<string,CaseDraft>();
 Dictionary<string,List<Entry>> entries=new Dictionary<string,List<Entry>>();
 string storeDir=Path.Combine(Journal.dir,"cases");
 bool storeError;
 static string CaseKey(string run,Signal x){
  using(var sha=SHA256.Create())return BitConverter.ToString(sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(run+"|"+x.number+"|"+x.time+"|"+x.key))).Replace("-","");
 }
 string LastState(string id){return entries.ContainsKey(id)?entries[id].Last().state:"Nowa";}
 void Remember(){
  if(activeId==""||editing==null)return;
  editing.text=noteInput.Text;editing.state=outcome.Text;
  editing.linked=attachFacts.Checked;editing.proof=attached;
  if(editing.Dirty)drafts[activeId]=editing;else drafts.Remove(activeId);
 }
 bool HasUnsavedCases(){Remember();return drafts.Count>0;}
 void RestoreCaseDraft(){
  if(!drafts.TryGetValue(activeId,out editing))editing=CleanCase(activeId);
  noteInput.Text=editing.text;
  outcome.SelectedItem=editing.state;
  attachFacts.Checked=editing.linked;
  // CheckedChanged must never rebind an old confirmation on refresh.
  attached=editing.proof;
 }
 void DiscardCaseDraft(){
  if(activeId==""||chosen==null)return;
  Remember();
  if(!drafts.ContainsKey(activeId))return;
  if(!testing&&MessageBox.Show("Odrzucić szkic wyłącznie tej sprawy?",Text,MessageBoxButtons.YesNo,
          MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
  drafts.Remove(activeId);ReadCases();RestoreCaseDraft();History();
 }
 bool DraftConflict(){
  return editing!=null&&editing.revision!=Tail(ForKey(entries,activeId));
 }
 bool ConfirmCaseClose(){if(!HasUnsavedCases())return (!studio.HasProjectDraft()&&!policyDraft)||MessageBox.Show("Pozostał szkic modelu lub ustawień źródeł. Odrzucić zmiany i zakończyć?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)==DialogResult.Yes;MessageBox.Show("Pozostały niezapisane szkice spraw. Zapisz lub świadomie wyczyść szkice przed zamknięciem.");return false;}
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
  attachFacts.Text="Powiąż dane okna #"+x.number+" z ustaleniem  ·  "+x.key;
  if(!changed){
   Remember();
   if(editing!=null&&!editing.Dirty&&DraftConflict()){RestoreCaseDraft();History();}
   if(attachFacts.Checked&&attached!=Proof(x))caseStatus.Text="Dane zmienione • odznacz i powiąż ponownie";
   return;
  }
  RestoreCaseDraft();
  cardTabs.SelectedIndex=0;
  History();
 }
 void History(){
  caseTrail.Text=entries.ContainsKey(activeId)?string.Join("\r\n\r\n",entries[activeId].AsEnumerable().Reverse().Select(r=>DateTime.Parse(r.utc).ToLocalTime().ToString("dd.MM.yyyy HH:mm:ss")+"   •   "+r.state+(String.IsNullOrEmpty(r.proof)?"":r.proof==Proof(chosen)?"   •   dane potwierdzone":"   •   dane zmienione")+"\r\n"+r.text)):"Brak wpisów operatora.";
  caseStatus.Text=storeError?"Błąd odczytu historii • zapis wstrzymany":
   DraftConflict()?"Nowsza wersja sprawy • zachowano szkic":
   attachFacts.Checked&&attached!=Proof(chosen)?"Dane zmienione • odznacz i powiąż ponownie":"Notatka lokalna • bez zmian ustawień Windows";
 }
 bool CurrentBatch(){
  try{return batch!=null&&!String.IsNullOrEmpty(batch.run)&&batch.run==Path.GetFileName(ReadRun());}catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
 }
 void SaveCase(){
  if(!CurrentBatch()){caseStatus.Text="Próba zmieniona lub niedostępna. Szkic zachowany. Odśwież dane.";return;}
  if(chosen==null||chosen.id!=activeId||batch==null||CaseKey(batch.run,chosen)!=activeId||storeError||alerts.SelectedItems.Count!=1||alerts.SelectedItems[0].Tag!=chosen){caseStatus.Text="Sprawdź odczyt i wybierz sprawę.";return;}
  Remember();
  if(DraftConflict()||outcome.SelectedIndex<0){caseStatus.Text="Sprawdź wersję i stan sprawy. Szkic zachowany.";return;}
  if(string.IsNullOrWhiteSpace(noteInput.Text)||noteInput.Text.Trim()=="Obserwacja •"){caseStatus.Text="Wpisz ustalenia lub uzasadnienie decyzji.";return;}
  string proof=attachFacts.Checked?attached:"";
  bool closing=Closes(outcome.Text)&&LastState(activeId)!=outcome.Text;
  if((closing||attachFacts.Checked)&&(String.IsNullOrEmpty(proof)||proof!=Proof(chosen))){
   caseStatus.Text="Sprawdź dane okna i jawnie powiąż je ze sprawą.";return;
  }
  if(closing&&!noteInput.Text.Any(Char.IsLetter)){caseStatus.Text="Opisz wynik weryfikacji. Sam numer okna nie wystarcza.";return;}
  if(!closing&&Closes(outcome.Text)&&String.IsNullOrEmpty(proof)){
   var prev=ForKey(entries,activeId).LastOrDefault();
   proof=prev==null?"":prev.proof;
   if(String.IsNullOrEmpty(proof)||proof!=Proof(chosen)){caseStatus.Text="Potwierdź dane okna przed uzupełnieniem zamkniętej sprawy.";return;}
  }
  var r=new Entry{id=activeId,utc=DateTime.UtcNow.ToString("o"),state=outcome.Text,text=noteInput.Text.Trim(),proof=proof};
  try{CommitCase(r);}
  catch(Exception e){caseStatus.Text="Brak potwierdzenia ("+e.GetType().Name+"). "+e.Message+" Szkic zachowany.";Journal.Log("Sprawy","Błąd zapisu",e.GetType().Name);return;}
  drafts.Remove(activeId);RestoreCaseDraft();
  alerts.SelectedItems[0].SubItems[2].Text=chosen.state=r.state;
  SelectCase(chosen);History();caseStatus.Text="Zapisano lokalnie • "+r.state;
 }
 void BuildAlerts(){
  var page=pages[14];
  var split=new SplitContainer{Dock=DockStyle.Fill,Width=1100,SplitterDistance=540,SplitterWidth=8,BackColor=Notice.ink};
  page.Controls.Add(split);
  alerts=Grid("alarms","Czas/111|Okno/66|Stan/104|Priorytet/135|Sygnał/125");
  split.Panel1.Controls.Add(alerts);alerts.ShowItemToolTips=true;
  alerts.ClientSizeChanged+=(s,e)=>{
   int w=alerts.ClientSize.Width;if(w<250)return;
   int[] widths={w<475?0:112,57,w<475?87:104,w<655?0:143};
   for(int i=0;i<widths.Length;i++)if(alerts.Columns[i].Width!=widths[i])alerts.Columns[i].Width=widths[i];
  };
  split.SizeChanged+=(s,e)=>{if(split.Width<40||split.Height<40)return;
   bool narrow=split.Width<800;var layoutMode=narrow?Orientation.Horizontal:Orientation.Vertical;
   if(split.Orientation!=layoutMode)split.Orientation=layoutMode;
   split.SplitterDistance=Math.Max(26,(narrow?split.Height:split.Width)*46/100);
  };
  split.Panel2.Controls.Add(cardTabs);
  caseHead=Line("Wybierz wskazanie",40,aqua,11);split.Panel2.Controls.Add(caseHead);
  foreach(var name in new[]{"Analiza","Dane okna","Obsługa i historia"})cardTabs.TabPages.Add(new TabPage(name){BackColor=card,Padding=new Padding(10)});
  evidence=Box();cardTabs.TabPages[0].Controls.Add(evidence);cardTabs.TabPages[1].Controls.Add(rawFacts);
  var pane=cardTabs.TabPages[2];pane.AutoScroll=true;
  var layout=new Panel{Dock=DockStyle.Fill,MinimumSize=new Size(310,380),BackColor=card};
  pane.Controls.Add(layout);layout.Controls.Add(caseTrail);
  caseStatus=Line("",35,gold);layout.Controls.Add(caseStatus);
  var acts=Tools(51);outcome.Items.AddRange(new[]{"Nowa","Przyjęta","W analizie","Eskalacja","Wyjaśniona","Fałszywy alarm","Otwarta ponownie"});
  outcome.SelectedIndex=0;acts.Controls.Add(outcome);ButtonFor(acts,"Zapisz wpis",SaveCase);
  ButtonFor(acts,"Obserwuj",()=>{outcome.SelectedItem="W analizie";if(!noteInput.Text.StartsWith("Obserwacja • "))noteInput.Text="Obserwacja • "+noteInput.Text;noteInput.Select(noteInput.Text.Length,0);noteInput.Focus();});layout.Controls.Add(acts);
  attachFacts.CheckedChanged+=(s,e)=>{attached=attachFacts.Checked?Proof(chosen):"";};
  layout.Controls.Add(attachFacts);
  var restore=Notice.ActionButton("Odrzuć szkic");restore.Dock=DockStyle.Bottom;
  restore.Click+=(s,e)=>DiscardCaseDraft();layout.Controls.Add(restore);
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
  var tools=Tools(48);page.Controls.Add(tools);
  ButtonFor(tools,"Obsłuż sprawę",()=>{if(chosen!=null){cardTabs.SelectedIndex=2;noteInput.Focus();}});
  tools.Controls[0].Name="primary";ButtonFor(tools,"Pokaż okno",()=>{if(chosen!=null)FocusRow(chosen.number);});
  ButtonFor(tools,"Mapa okna",()=>{if(chosen!=null)studio.Locate(chosen.number.ToString());});
  ButtonFor(tools,"Zalecenie",()=>{cardTabs.SelectedIndex=0;evidence.Focus();});
  ButtonFor(tools,"Bieżące mitygacje",Advice);
  ButtonFor(tools,"Hunter",()=>OpenPage(HunterPage));
  noteInput.TextChanged+=(s,e)=>{if(noteInput.TextLength>0)caseStatus.Text="Szkic lokalny  ·  wpis niezapisany";};
  alerts.ShowItemToolTips=true;
  alerts.SelectedIndexChanged+=(s,e)=>{if(!rebuilding&&alerts.SelectedItems.Count==1){requireChoice=false;SelectCase((Signal)alerts.SelectedItems[0].Tag);}};
  alerts.KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Enter&&alerts.SelectedItems.Count==1){SelectCase((Signal)alerts.SelectedItems[0].Tag);cardTabs.SelectedIndex=0;e.SuppressKeyPress=true;}};
  alerts.DoubleClick+=(s,e)=>{if(chosen!=null)cardTabs.SelectedIndex=2;};
 }
 void CaseFor(int number,string exact=null){
  if(!CurrentBatch()){Say("Brak aktualnego odczytu. Odśwież dane.");return;}
  var options=AllCases(batch).Where(v=>v.number==number&&(exact==null||CaseKey(batch.run,v)==exact)).ToArray();
  if(options.Length==0){Say("Brak sprawy w tym zakresie lub próbie.");return;}
  Remember();ClearFilter();requireChoice=options.Length>1;
  if(requireChoice){rebuilding=true;findCase.Text="#"+number;rebuilding=false;}
  chosen=requireChoice?null:options[0];OpenPage(14);DisplayAlerts();
  if(requireChoice){caseHead.Text="Wybierz jedną ze spraw dla #"+number;evidence.Text="Wiele wskazań. Wybierz właściwy wiersz.";alerts.Focus();}
 }
 void DisplayAlerts(){
  string wanted=chosen==null||batch==null?"":chosen.id??CaseKey(batch.run,chosen);
  rebuilding=true;alerts.BeginUpdate();alerts.Items.Clear();
  alertInfo.Text=batch==null?(BeforeFirstTrial()?"Brak pomiaru":"Luka obserwacji"):batch.last==0?"Brak pomiaru":(Stale(batch)?"Dane historyczne":"Ostatnie okno "+batch.last)+"    •    Baza zachowań "+batch.training+" / 20    •    Wskazania "+batch.items.Count;
  ListViewItem match=null;
  if(batch!=null)foreach(var x in AllCases(batch)){
   x.id=CaseKey(batch.run,x);x.state=LastState(x.id);if(!Matches(x))continue;
   var item=new ListViewItem(new[]{x.Clock(),x.number.ToString(),x.state,x.Level(),x.title}){Tag=x,ForeColor=x.rank==3?Notice.red:x.rank==2?Notice.amber:Skin.Ink};
   item.ToolTipText=x.Clock()+"   ·   "+x.Level()+"   ·   "+x.title;alerts.Items.Add(item);
   if(wanted==x.id)match=item;
  }
  alerts.EndUpdate();if(batch!=null&&batch.totals!=null&&batch.last>0)alertInfo.Text="Okna do oceny "+batch.totals.review+"   •   Sygnały "+batch.items.Count+"   •   Relacje "+batch.totals.relations+"   •   Sprawy "+AllCases(batch).Count()+"   •   Wpisy "+AllCases(batch).Where(x=>entries.ContainsKey(x.id)).Sum(x=>entries[x.id].Count)+"   •   Widoczne "+alerts.Items.Count;
  if(!requireChoice&&match==null&&alerts.Items.Count>0&&wanted=="")match=alerts.Items[0];
  if(match!=null){match.Selected=true;match.EnsureVisible();SelectCase((Signal)match.Tag);}
  else{
   Remember();activeId="";chosen=null;noteInput.Clear();caseTrail.Clear();rawFacts.Clear();caseStatus.Text="";
   caseHead.Text="Wybierz sprawę";cardTabs.SelectedIndex=0;
   evidence.Text=batch==null?(BeforeFirstTrial()?FirstTrialHint:"Brak aktualnego odczytu."):wanted!=""?"Sprawa poza zakresem lub filtrem. Poszerz zakres albo wyczyść filtr.":"Brak wskazań w tym zakresie.";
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
   batch=new Batch{run=Path.GetFileName(ReadRun()),last=2,time=signals[0].time,items=signals};
   OpenPage(14);PerformLayout();DisplayAlerts();
   if(chosen==null||rawFacts.Text!="ID 1"||cardTabs.Width<200)throw new Exception("Case selection");
   if(HasUnsavedCases())throw new Exception("Clean selection reported as a draft");
   outcome.SelectedItem="W analizie";
   if(!HasUnsavedCases())throw new Exception("Unprotected status-only draft");
   outcome.SelectedItem="Nowa";
   if(HasUnsavedCases())throw new Exception("Reverted status still dirty");
   attachFacts.Checked=true;
   if(!HasUnsavedCases())throw new Exception("Unprotected proof-only draft");
   stateFilter.SelectedIndex=3;
   if(chosen.key!="change"||attachFacts.Checked||!HasUnsavedCases())throw new Exception("Cross-case proof");
   ClearFilter();DisplayAlerts();alerts.Items[0].Selected=true;
   if(!attachFacts.Checked||!HasUnsavedCases())throw new Exception("Proof lost on return");
   attachFacts.Checked=false;
   if(HasUnsavedCases()||entries.Count!=0)throw new Exception("Reverted draft or selection wrote a record");
   attachFacts.Checked=true;noteInput.Text="  mój szkic  ";string initialProof=attached;
   stateFilter.SelectedIndex=3;signals[0].facts="ID 2";
   ClearFilter();DisplayAlerts();alerts.Items[0].Selected=true;
   SaveCase();
   if(attached!=initialProof||!attachFacts.Checked||noteInput.Text!="  mój szkic  "||entries.Count!=0)
    throw new Exception("Silently rebound proof");
   DiscardCaseDraft();signals[0].facts="ID 1";
   if(HasUnsavedCases())throw new Exception("Draft not explicitly discarded");
   cardTabs.SelectedIndex=2;outcome.SelectedIndex=2;noteInput.Text="próba ść";DisplayAlerts();
   if(noteInput.Text!="próba ść"||cardTabs.SelectedIndex!=2)throw new Exception("Case refresh");
   stateFilter.SelectedIndex=3;
   if(chosen==null||chosen.key!="change"||noteInput.Text!="")throw new Exception("Case filter");
   ClearFilter();DisplayAlerts();alerts.Items[0].Selected=true;
   if(chosen.key!="gap"||noteInput.Text!="próba ść")throw new Exception("Case draft");
   cardTabs.SelectedIndex=2;
   SaveCase();string id=activeId;
   entries.Clear();ReadCases();
   if(HasUnsavedCases())throw new Exception("Saved status left dirty");
   if(LastState(id)!="W analizie"||entries[id][0].text!="próba ść"||LastState(signals[1].id)!="Nowa")throw new Exception("Case storage "+caseStatus.Text);
   outcome.SelectedIndex=4;noteInput.Text="#2";SaveCase();
   if(entries[id].Count!=1)throw new Exception("Unbound explanation");
   attachFacts.Checked=true;SaveCase();
   if(entries[id].Count!=1)throw new Exception("Missing verification");
   noteInput.Text="wynik testu #2";string run=batch.run;batch.run="other";SaveCase();batch.run=run;
   if(entries[id].Count!=1||noteInput.Text!="wynik testu #2")throw new Exception("Changed trial");
   string facts=chosen.facts;chosen.facts="changed";SaveCase();chosen.facts=facts;
   if(entries[id].Count!=1)throw new Exception("Stale evidence");
   simulateReadFailure=true;SaveCase();simulateReadFailure=false;
   if(entries[id].Count!=1||noteInput.Text!="wynik testu #2"||Directory.GetFiles(storeDir,"*.json").Length!=2)throw new Exception("Final read fault");
   SaveCase();entries.Clear();ReadCases();
   if(storeError||entries[id].Last().proof!=Proof(chosen)||Directory.GetFiles(storeDir,"*.json").Length!=2)throw new Exception("Case proof or duplicate");
   if(entries[id].Count!=2||LastState(id)!="Wyjaśniona")throw new Exception("Case history");
   outcome.SelectedIndex=6;noteInput.Text="ponownie";SaveCase();
   if(entries[id].Count!=3||LastState(id)!="Otwarta ponownie")throw new Exception("Case reopen");
   var oldView=entries[id].ToList();entries[id].RemoveAt(2);
   noteInput.Text="konflikt";SaveCase();
   if(noteInput.Text!="konflikt"||Directory.GetFiles(storeDir,"*.json").Length!=3)throw new Exception("Stale write");
   entries[id]=oldView;
   string legacy=Path.Combine(storeDir,"00001.json");
   File.WriteAllText(legacy,new JavaScriptSerializer().Serialize(new {id=signals[1].id,state="W analizie",text="starszy format",utc=DateTime.UtcNow.ToString("o")}));
   ReadCases();if(storeError||LastState(signals[1].id)!="W analizie")throw new Exception("Legacy entry");
   string lastFile=Directory.GetFiles(storeDir,"v1-*.json").OrderBy(t=>t).Last();
   string originalText=File.ReadAllText(lastFile);
   File.WriteAllText(lastFile,originalText.Replace("ponownie","inna treść"));ReadCases();
   if(!storeError||entries[id].Count!=3)throw new Exception("Corrupt case chain");
   File.WriteAllText(lastFile,originalText);ReadCases();
   if(storeError||LastState(id)!="Otwarta ponownie")throw new Exception("Reopen readback");
   var original=storeDir;storeDir=Directory.GetFiles(original,"*.json").First();
   noteInput.Text="zachowaj";SaveCase();storeDir=original;
   if(entries[id].Count!=3||noteInput.Text!="zachowaj"||!HasUnsavedCases()||!caseStatus.Text.Contains("Exception"))throw new Exception("Write error or lost draft");
   findCase.Text="#999";if(alerts.Items.Count!=0)throw new Exception("Window filter");
   CaseFor(2);if(chosen!=null||alerts.Items.Count!=2||alerts.SelectedItems.Count!=0)throw new Exception("Ambiguous target");
   if(CaseKey("different",signals[0])==id)throw new Exception("Run collision");
   CaseFor(2,id);if(chosen==null||chosen.number!=2||noteInput.Text!="zachowaj")throw new Exception("Window return");
  }finally{if(Directory.Exists(storeDir))Directory.Delete(storeDir,true);}
 }
}
