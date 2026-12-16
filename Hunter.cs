using System.IO;
using System;
using System.Drawing;
using System.Collections.Generic;
using System.Linq;
using System.Diagnostics;
using System.Windows.Forms;

class PairBasis {
 public int[] sources{get;set;} public int n{get;set;} public int[] before{get;set;}
 public int? first{get;set;} public int? last{get;set;} public int[] windows{get;set;}
 public bool available{get;set;} public bool changed{get;set;}
 public int reference_age_windows{get;set;} public bool retained{get;set;}
}
class Episode {
 public string key{get;set;} public int[] sources{get;set;} public int first{get;set;} public int last{get;set;}
 public int[] windows{get;set;}
}
class EpisodeRow {
 public string id;public Episode episode;public List<Signal> all,visible;
}
class Observation {
 public string provenance{get;set;}
 public string monitor{get;set;}public string hypothesis{get;set;} public string operation{get;set;}
 public int number{get;set;} public string time{get;set;} public bool broken{get;set;}
 public int?[] counts{get;set;} public int[] before{get;set;} public int prior{get;set;}
 public int[] backlog{get;set;} public int[] denied{get;set;} public int?[] votes{get;set;}
 public bool unbound{get;set;}
 public List<PairBasis> pairs{get;set;} public int[] pair_n{get;set;} public int? observer{get;set;} public string observer_source{get;set;} public string[] model_ids{get;set;}
 public bool Full {get{return counts.All(x=>x.HasValue);}}
}
class AuditTotals {
 public int[] valid{get;set;} public int[] match{get;set;} public int[] lab{get;set;}
 public int relations{get;set;} public int verified{get;set;} public int agree{get;set;} public int review{get;set;}
 public int missing{get;set;} public int unbound{get;set;} public int allow{get;set;}
 public int hold{get;set;} public int notes{get;set;} public int expected{get;set;}
}
partial class Studio {
 public void OpenSource(int j,int no){
  Page(0);source.SelectedIndex=j;ShowChannels();
  foreach(ListViewItem it in history.Items)if(it.Text==no.ToString()){it.Selected=true;it.EnsureVisible();history.Focus();return;}
  channelSummary.Text="Okno #"+no+" poza zakresem. Poszerz zakres i odśwież.";
 }
}
partial class Tray {
 const int HunterPage=17;
 static readonly int[][] pairKeys={new[]{0,1},new[]{0,2},new[]{0,3},new[]{1,2},new[]{1,3},new[]{2,3}};
 readonly string[] channelNames={"System","Application","Defender","Security"};
 ListView queue;
 Label hStatus,hSelection;
 TabControl insights=new SheetTabs{Dock=DockStyle.Fill};
 TextBox change=Box(),proofBox=Box(),opinion=Box(),effect=Box(),trail=Box(),auditBox=Box(),baseBox=Box();
 ComboBox hSource=Pick(),hQuality=Pick(),hState=Pick();
 static ComboBox Pick(){return new Picker{Width=158,DropDownStyle=ComboBoxStyle.DropDownList};}
 Panel scrollTime=new Panel{Height=73,Dock=DockStyle.Top,AutoScroll=true};
 sealed class TimeStrip:Panel { public TimeStrip(){SetStyle(ControlStyles.Selectable|ControlStyles.OptimizedDoubleBuffer,true);} }
 Panel strip=new TimeStrip{Height=53,BackColor=Notice.ink,Cursor=Cursors.Hand};
 Label stripText;
 string focusKey="",focusRun="",focusEpisode="";
 HashSet<string> expandedEpisodes=new HashSet<string>();
 List<EpisodeRow> episodeRows=new List<EpisodeRow>();
 int focusNumber,rangeOnLeave=-1;
 bool paintingHunter;
 List<Observation> reference,previousReference,preview;
 string referenceRun;
 bool pausedReference;
 int referenceVersion;
 readonly List<string> referenceLog=new List<string>();
 Dictionary<int,Observation> index=new Dictionary<int,Observation>();
 List<Signal> cases=new List<Signal>();
 Signal selectedSignal;
 Observation selectedPoint;
 void BuildHunter(){
  var host=pages[HunterPage];
  var split=new SplitContainer{Width=1180,Dock=DockStyle.Fill,SplitterDistance=425,SplitterWidth=7,BackColor=Notice.ink};
  host.Controls.Add(split);
  queue=new DetailTable{View=View.Details,FullRowSelect=true,HideSelection=false,MultiSelect=false,BackColor=card,ForeColor=fg,Dock=DockStyle.Fill,Cursor=Cursors.Hand,BorderStyle=BorderStyle.None};
  queue.Columns.Add("Okno / epizod",115);queue.Columns.Add("Stan",116);queue.Columns.Add("Wskazanie",136);
  split.Panel1.Controls.Add(queue);queue.ShowItemToolTips=true;
  split.SizeChanged+=(s,e)=>{if(split.Width<50||split.Height<50)return;
   bool narrow=split.Width<820;var mode=narrow?Orientation.Horizontal:Orientation.Vertical;
   if(split.Orientation!=mode){split.Orientation=mode;split.SplitterDistance=(narrow?split.Height:split.Width)*42/100;}
  };
  split.Panel2.Controls.Add(insights);
  string[] names={"Co się zmieniło","Dowody i braki","Hipotezy modeli","Skutki","Historia","Miary","Wzorzec"};
  int k=0;
  insights.Multiline=true;
  foreach(var box in new[]{change,proofBox,opinion,effect,trail,auditBox,baseBox}){
   var tab=new TabPage(names[k++]){BackColor=card,Padding=new Padding(10)};
   tab.Controls.Add(box);insights.TabPages.Add(tab);
  }
  var controls=Tools(78);insights.TabPages[6].Controls.Add(controls);
  ButtonFor(controls,"Podgląd 20",PreviewBase);
  ButtonFor(controls,"Zatwierdź",()=>ReferenceChange("Zatwierdzono"));
  ButtonFor(controls,"Wstrzymaj / wznów",()=>ReferenceChange(pausedReference?"Wznowiono":"Wstrzymano"));
  ButtonFor(controls,"Przywróć",()=>ReferenceChange("Przywrócono"));
  hSelection=Line("",34,aqua);split.Panel2.Controls.Add(hSelection);
  var actions=Tools(46);host.Controls.Add(actions);
  ButtonFor(actions,"Sprawa i notatka",OpenHunterCase);
  ButtonFor(actions,"Analizuj okno",()=>{if(selectedPoint!=null){rangeOnLeave=period.SelectedIndex;FromSignal(selectedSignal,selectedPoint);}});
  ButtonFor(actions,"Mapa relacji",()=>{if(selectedPoint!=null){rangeOnLeave=period.SelectedIndex;studio.Locate(focusNumber.ToString());}});
  ButtonFor(actions,"Kanał",()=>{
   if(selectedPoint==null)return;
   int j=hSource.SelectedIndex-1;
   if(j<0&&selectedSignal!=null&&selectedSignal.sources.Length==1)j=selectedSignal.sources[0];
   if(j<0){hSource.Focus();Say("Wybierz kanał z listy źródeł.");return;}
   rangeOnLeave=period.SelectedIndex;studio.OpenSource(j,focusNumber);
  });
  ButtonFor(actions,"Epizod ±",ToggleEpisode);
  ButtonFor(actions,"Zbadaj zależności",()=>{
   if(!File.Exists(FileAt("STOP"))||Running()){hStatus.Text="Badanie zależności jest dostępne wyłącznie na wstrzymanej próbie.";return;}
   shadow=true;RefreshNotices();insights.SelectedIndex=6;
  });
  ButtonFor(actions,"Zakończ porównanie",()=>{shadow=false;RefreshNotices();});
  var filters=Tools(42);host.Controls.Add(filters);
  hSource.Items.Add("Wszystkie źródła");hSource.Items.AddRange(channelNames);
  hQuality.Items.AddRange(new[]{"Całość","Pełny odczyt","Luka","Baza poniżej 20","Bez rewizji"});
  hState.Items.Add("Każdy stan");hState.Items.AddRange(outcome.Items.Cast<object>().ToArray());
  foreach(var box in new[]{hSource,hQuality,hState}){
   box.SelectedIndex=0;filters.Controls.Add(box);
   box.SelectedIndexChanged+=(s,e)=>{RenderHunter();};
  }
  stripText=Line("Oś czasu",26,fg,9);host.Controls.Add(stripText);host.Controls.Add(scrollTime);scrollTime.Controls.Add(strip);scrollTime.SizeChanged+=(s,e)=>FitStrip();
  hStatus=Line("Niewyjaśnione zachowania",48,aqua,11);host.Controls.Add(hStatus);
  strip.TabStop=true;strip.AccessibleName="Oś wskazań. Strzałki wybierają przedział, Enter otwiera okno.";
  strip.PreviewKeyDown+=(s,e)=>{if(new[]{Keys.Left,Keys.Right,Keys.Home,Keys.End,Keys.Enter}.Contains(e.KeyCode))e.IsInputKey=true;};
  strip.KeyDown+=(s,e)=>{
   if(batch==null||batch.points.Count==0)return;
   var pts=batch.points;int i=pts.FindIndex(p=>p.number==focusNumber);
   if(e.KeyCode==Keys.Left)i--;else if(e.KeyCode==Keys.Right)i++;else if(e.KeyCode==Keys.Home)i=0;
   else if(e.KeyCode==Keys.End)i=pts.Count-1;else if(e.KeyCode!=Keys.Enter)return;
   i=Math.Max(0,Math.Min(i,pts.Count-1));e.SuppressKeyPress=true;
   scrollTime.AutoScrollPosition=new Point(Math.Max(0,strip.Width*i/pts.Count-scrollTime.ClientSize.Width/2),0);
   if(e.KeyCode==Keys.Enter)PickPoint(pts[i]);else DescribePoint(pts[i],null);
  };
  strip.GotFocus+=(s,e)=>strip.Invalidate();strip.LostFocus+=(s,e)=>strip.Invalidate();
  strip.Paint+=(s,e)=>DrawStrip(e.Graphics);
  strip.MouseMove+=(s,e)=>{var p=At(e.X);if(p!=null)stripText.Text="#"+p.number+"   "+p.time+"   •   "+Counts(p)+"    |    Kliknij, aby zbadać okno";};
  strip.MouseClick+=(s,e)=>{strip.Focus();var p=At(e.X);if(p!=null)PickPoint(p);};
  queue.SelectedIndexChanged+=(s,e)=>{if(!paintingHunter&&queue.SelectedItems.Count==1)SelectHunterRow(queue.SelectedItems[0].Tag,false);};
  queue.MouseClick+=(s,e)=>{var it=queue.GetItemAt(e.X,e.Y);if(it!=null){SelectHunterRow(it.Tag,true);insights.SelectedIndex=0;}};
  queue.KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Enter&&queue.SelectedItems.Count==1){SelectHunterRow(queue.SelectedItems[0].Tag,true);insights.SelectedIndex=0;change.Focus();e.SuppressKeyPress=true;}};
 }
 static IEnumerable<Signal> AllCases(Batch b){return b.items.Concat(b.extra??new List<Signal>());}
 string Counts(Observation p){
  return string.Join("  ·  ",channelNames.Select((n,j)=>n+" "+(p.counts[j].HasValue?p.counts[j].ToString():"brak")));
 }
 HashSet<int> marks=new HashSet<int>();
 Observation At(int x){
  if(batch==null||batch.points==null||batch.points.Count==0)return null;
  return batch.points[Math.Min(batch.points.Count-1,Math.Max(0,x)*batch.points.Count/Math.Max(1,strip.Width))];
 }
 void FitStrip(){
  int n=batch==null||batch.points==null?0:batch.points.Count;
  int width=Math.Max(scrollTime.ClientSize.Width,5*n);
  if(width!=strip.Width){
   strip.Width=width;
   if(n>0){
    int i=batch.points.FindIndex(p=>p.number==focusNumber);
    scrollTime.AutoScrollPosition=new Point(Math.Max(0,i<0?width-scrollTime.ClientSize.Width:i*width/n-scrollTime.ClientSize.Width/2),0);
   }
   strip.Invalidate();
  }
 }
 void DrawStrip(Graphics g){
  if(batch==null||batch.points==null||batch.points.Count==0)return;
  var pts=batch.points;int n=pts.Count;
  for(int j=0;j<n;j++){
   var p=pts[j];int x=(j*strip.Width+n-1)/n,w=Math.Max(1,((j+1)*strip.Width+n-1)/n-x);
   int h=!p.Full?24:marks.Contains(p.number)?33:9;
   g.FillRectangle(!p.Full?Brushes.Orange:marks.Contains(p.number)?Brushes.CornflowerBlue:Brushes.Turquoise,x,42-h,w,h);
   if(p.broken)g.DrawLine(Pens.Red,x,0,x,44);
   if(!p.Full&&marks.Contains(p.number))g.FillRectangle(Brushes.CornflowerBlue,x,9,w,6);
   if(p.number==focusNumber)using(var b=new SolidBrush(Skin.Ink))g.FillRectangle(b,x,45,Math.Max(3,w),4);
  }
  if(strip.Focused)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(strip.ClientRectangle,-1,-1),Skin.Ink,Skin.Paper);
 }
 bool Includes(Signal s){
  var p=index[s.number];
  if(hSource.SelectedIndex>0&&!s.sources.Contains(hSource.SelectedIndex-1))return false;
  if(hState.SelectedIndex>0&&hState.Text!=s.state)return false;
  switch(hQuality.SelectedIndex){case 1:return p.Full;case 2:return !p.Full;case 3:return p.pair_n==null?p.prior<20:p.pair_n.Any(n=>n>=0&&n<20);case 4:return p.unbound;}
  return true;
 }
 void RenderHunter(){
  var watch=Stopwatch.StartNew();
  paintingHunter=true;queue.BeginUpdate();queue.Items.Clear();queue.Groups.Clear();
  try{
   index.Clear();cases.Clear();episodeRows.Clear();marks.Clear();selectedSignal=null;selectedPoint=null;
   foreach(var box in new[]{change,proofBox,opinion,effect,trail,auditBox,baseBox})box.Clear();
   hSelection.Text="";stripText.Text="Pomarańczowy • luka     Czerwony • przerwa     Niebieski • wskazanie     Turkus • pełny odczyt     Kliknij przedział";
   if(batch!=null&&focusRun!=batch.run){focusKey="";focusNumber=0;focusEpisode="";expandedEpisodes.Clear();focusRun=batch.run;preview=null;referenceRun=focusRun;ReloadReferences();}
   if(batch==null||batch.points==null||batch.points.Count==0){hStatus.Text="Niewyjaśnione zachowania    /    Brak pomiaru";return;}
   var points=batch.points;index=points.ToDictionary(x=>x.number);
   cases=AllCases(batch).OrderByDescending(x=>x.number).ToList();
   foreach(var s in cases){s.id=CaseKey(batch.run,s);s.state=LastState(s.id);marks.Add(s.number);}
   var measured=DateTime.Parse(batch.time).ToUniversalTime();var age=(DateTime.UtcNow-measured).TotalSeconds;
   string ageText=age<0?"błąd zegara":age<3600?((int)age)+" s temu":age<86400?((int)(age/3600))+" godz. temu":"archiwum "+measured.ToString("yyyy-MM-dd HH:mm")+" UTC";
   int full=points.Count(p=>p.Full);
   hStatus.Text="Niewyjaśnione zachowania    /    #"+points[0].number+" – "+batch.last+"    •    pełne "+full+"/"+points.Count+"    •    "+ageText+"    •    projekcja "+Observer(points.Last())+"    •    baza pełna "+batch.training+"/20";
   var visible=cases.Where(Includes).ToList();
   ListViewItem match=null;
   episodeRows.Clear();
   var episodes=batch.episodes??cases.Select(s=>new Episode{key=s.key,first=s.number,last=s.number,sources=s.sources,windows=new[]{s.number}}).ToList();
   var byWindow=cases.ToLookup(s=>s.number);
   var visibleIds=new HashSet<string>(visible.Select(s=>s.id));
   foreach(var ep in episodes.OrderByDescending(g=>g.last)){
    var all=ep.windows.SelectMany(n=>byWindow[n]).Where(s=>s.key==ep.key).OrderByDescending(s=>s.number).ToList();
    var shown=all.Where(s=>visibleIds.Contains(s.id)).ToList();if(shown.Count==0)continue;
    var row=new EpisodeRow{id=all.Last().id,episode=ep,all=all,visible=shown};episodeRows.Add(row);
    bool multi=all.Count>1;
    if(multi){
     if(shown.Any(s=>s.id==focusKey))expandedEpisodes.Add(row.id);
     var lastEntry=all.Where(s=>entries.ContainsKey(s.id)).SelectMany(s=>entries[s.id]).OrderByDescending(e=>e.utc).FirstOrDefault();
     var head=new ListViewItem(new[]{(expandedEpisodes.Contains(row.id)?"− ":"+ ")+"#"+ep.first+"–"+ep.last,shown.Count+"/"+all.Count+" okien",all[0].title+" | "+string.Join(", ",ep.sources.Select(j=>channelNames[j]))+(lastEntry==null?"":" | "+lastEntry.state)}){Tag=row,ForeColor=aqua};
     queue.Items.Add(head);if(focusEpisode==row.id&&focusKey=="")match=head;
    }
    if(!multi||expandedEpisodes.Contains(row.id))foreach(var signal in shown){
     var it=new ListViewItem(new[]{"#"+signal.number,signal.state,signal.title}){Tag=signal,ForeColor=signal.rank>1?gold:fg};
     queue.Items.Add(it);if(signal.id==focusKey)match=it;
    }
   }
   if(match==null&&focusNumber==0&&queue.Items.Count>0)match=queue.Items[0];
   if(match!=null){match.Selected=true;match.EnsureVisible();SelectHunterRow(match.Tag,false);}
   else if(focusNumber!=0&&index.ContainsKey(focusNumber)&&focusKey=="")DescribePoint(index[focusNumber],null);
   else {hSelection.Text=visible.Count==0?"Brak spraw w filtrze":"Poprzednia sprawa poza zakresem";change.Text=batch.training<20?"Brak podstawy porównania • "+batch.training+"/20. Kliknij oś czasu.":"Kliknij oś czasu lub wybierz sprawę.";}
   var a=batch.totals;
   var response=cases.Where(s=>entries.ContainsKey(s.id)).Select(s=>(DateTime.Parse(entries[s.id].First().utc).ToUniversalTime()-DateTime.Parse(s.time).ToUniversalTime()).TotalSeconds).Where(v=>v>=0).OrderBy(v=>v).ToList();
   string service=response.Count==0?"brak wpisu":response[(response.Count-1)/2].ToString("F0")+" s (mediana, n="+response.Count+")";

   if(visible.Count==0&&focusNumber==0)change.Text+="\r\n\r\n"+Counts(points.Last())+"\r\nWybierz kartę Miary lub kliknij pomiar na osi czasu.";

   auditBox.Text="Zakres od "+points.First().time+" do "+batch.time+"\r\nPełne "+full+" / wykonane w widoku "+points.Count+" / nominalnie od startu "+a.expected+
    "\r\nOkna do oceny "+a.review+" • sygnały Alertów "+batch.items.Count+" • relacje "+a.relations+" (w tym osobne "+batch.extra.Count+")"+
    "\r\nEpizody w filtrze "+episodeRows.Count+" • sprawy w zakresie "+cases.Count+" • z wpisem "+cases.Count(s=>entries.ContainsKey(s.id))+" • wpisy "+cases.Where(s=>entries.ContainsKey(s.id)).Sum(s=>entries[s.id].Count)+" • czas do pierwszego wpisu "+service+
    "\r\n\r\nBielik / GPT-OSS   •   ważne "+string.Join(" / ",a.valid)+"   •   zgodne z regułą "+string.Join(" / ",a.match)+"   •   próby kontrolne "+string.Join(" / ",a.lab)+
    "\r\nPary zgodne "+a.agree+" • ważne z oboma ID "+a.verified+
    "\r\nALLOW "+a.allow+" • HOLD "+a.hold+" • brak decyzji "+a.missing+" • zgodne wpisy "+a.notes+" • nieustalona wersja zasad "+a.unbound+
     "\r\nFPR / FNR / czułość: brak niezależnych etykiet.\r\nDo kontroli • "+string.Join(", ",points.Where(p=>p.unbound).Select(p=>"#"+p.number))+
    "\r\n\r\n"+string.Join("\r\n",channelNames.Select((n,j)=>n+" • pełne "+points.Count(p=>p.counts[j].HasValue)+" • odmowy "+points.Count(p=>p.denied.Contains(j))+" • zera "+points.Count(p=>p.counts[j]==0)));
  }finally{queue.EndUpdate();paintingHunter=false;FitStrip();strip.Invalidate();Journal.Log("Hunter","Render", "wiersze="+queue.Items.Count+"; epizody="+episodeRows.Count+"; surowe="+cases.Count,watch.ElapsedMilliseconds);}
 }
 static string Observer(Observation p){return p.observer.HasValue?"v"+p.observer.Value:"nieustalona";}
 void SelectHunterRow(object tag,bool activate){
  var episode=tag as EpisodeRow;
  if(episode!=null){
   focusEpisode=episode.id;focusKey="";focusNumber=0;selectedSignal=null;selectedPoint=null;
   hSelection.Text="Epizod #"+episode.episode.first+"–"+episode.episode.last;
   change.Text="Wskazania "+episode.visible.Count+"/"+episode.all.Count+" • "+string.Join(", ",episode.episode.sources.Select(j=>channelNames[j]))+"\r\n"+string.Join("\r\n",episode.all.Select(x=>"#"+x.number+" • "+x.state+" • "+Counts(index[x.number])))+"\r\nRozwiń epizod i wybierz konkretne okno.";
   proofBox.Text="Epizod nie stanowi odrębnej sprawy ani nowego dowodu. Powtarzające się relacje mogą mieć tę samą podstawę odniesienia.";
   trail.Text=string.Join("\r\n",episode.all.Where(x=>entries.ContainsKey(x.id)).Select(x=>"#"+x.number+" • "+entries[x.id].Last().utc+" • "+LastState(x.id)));
   opinion.Clear();effect.Clear();baseBox.Clear();
   if(activate)ToggleEpisode();
  }else SelectSignal((Signal)tag);
 }
 void ToggleEpisode(){
  if(queue.SelectedItems.Count!=1)return;
  var row=queue.SelectedItems[0].Tag as EpisodeRow;
  if(row==null){row=episodeRows.FirstOrDefault(e=>e.all.Any(s=>s.id==focusKey));}
  if(row==null||row.all.Count<2)return;
  focusEpisode=row.id;focusKey="";focusNumber=0;
  if(!expandedEpisodes.Add(row.id))expandedEpisodes.Remove(row.id);
  RenderHunter();
 }
 void SelectSignal(Signal x){focusEpisode="";DescribePoint(index[x.number],x);}
 void PickPoint(Observation p){
  focusEpisode="";var found=cases.Where(s=>s.number==p.number&&Includes(s)).ToList();
  if(found.Count>1){queue.SelectedItems.Clear();DescribePoint(p,null);CaseFor(p.number);return;}
  var signal=found.SingleOrDefault();
  if(signal!=null){
   focusNumber=p.number;focusKey=signal.id;RenderHunter();insights.SelectedIndex=0;return;
  }
  queue.SelectedItems.Clear();DescribePoint(p,null);insights.SelectedIndex=0;
 }
 void DescribePoint(Observation p,Signal x){
  var timer=Stopwatch.StartNew();
  focusNumber=p.number;focusKey=x==null?"":x.id;selectedPoint=p;selectedSignal=x;
  hSelection.Text="#"+p.number+"   •   "+(x==null?"Pomiar":x.Level()+"   •   "+x.state);
  change.Text=(x==null?"Pomiar bez wybranej sprawy":x.title+"\r\n"+x.details)+"\r\n\r\n"+Counts(p)+
   "\r\n"+(p.prior<20?"Brak podstawy porównania dla pełnego wzorca • ": "Historia globalna • ")+p.prior+"/20 wcześniejszych pełnych okien."+
   "\r\n"+(p.pair_n==null?"":string.Join("\r\n",pairKeys.Select((key,j)=>channelNames[key[0]]+" + "+channelNames[key[1]]+" • "+(p.pair_n[j]<0?"brak odczytu":p.pair_n[j]+"/20")+(p.pairs.Any(b=>b.sources.SequenceEqual(key))?" • nowe współwystąpienie":""))))+
   "\r\n\r\n"+(p.broken?"Przerwa czasowa. ":"")+(p.backlog.Length>0?"Kolejka. Czas wystąpienia nieustalony. ":"")+(x==null?"":x.recovery+"\r\n"+x.step);
  proofBox.Text="R1   •   interfejs "+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(3)+"   •   projekcja historyczna "+Observer(p)+"\r\nŹródło: "+(p.observer_source??"nieustalona")+"\r\nWersja monitora: "+(p.monitor??"nieustalona")+".\r\n"+p.time+"   •   "+(p.Full?"pełne kanały":"niepełne kanały")+"\r\n"+(p.unbound?"Wersja zasad nieustalona. Do kontroli.\r\n":"")+
   (x==null?Counts(p):x.facts)+"\r\n\r\nDowody R1 (w obrębie próby; ten sam kanał i okno = wspólne źródło)\r\n"+
   (p.pairs==null?"":string.Join("\r\n",p.pairs.Where(b=>b.changed).Select(b=>channelNames[b.sources[0]]+" + "+channelNames[b.sources[1]]+" • okna "+string.Join(", ",b.windows)+" • wiek podstawy "+b.reference_age_windows+" okien"+(b.retained?" • zachowana; nie jest nowym niezależnym dowodem":"")+" • ID lokalne "+string.Join(", ",b.sources.SelectMany(j=>b.windows.Concat(new[]{p.number}).Select(n=>"w"+n+":"+channelNames[j]))))))+"\r\n\r\nSąsiednie okna w zakresie\r\n"+string.Join("\r\n",batch.points.Where(y=>Math.Abs(y.number-p.number)<=3).Select(y=>"#"+y.number+"  "+Counts(y)));
  opinion.Text="−1 luka  •  0 bez wskazań  •  1 błąd  •  2 krytyczne  •  3 Defender\r\nOceny okna   •   Bielik / GPT-OSS   "+string.Join(" / ",p.votes.Select(v=>v.HasValue?v.ToString():"brak"))+
   (p.votes.All(v=>v.HasValue)&&p.votes[0]!=p.votes[1]?"   •   rozbieżność":"")+
   "\r\nID: "+(p.model_ids==null?"brak":string.Join(" / ",p.model_ids.Select(m=>m??"brak")))+"\r\nOceny hipotezy obu modeli niedostępne. Te same liczniki mają wspólne źródło.\r\n\r\nPytanie do niezależnej oceny\r\nCo się zmieniło? Wskaż identyfikatory dowodów, alternatywne wyjaśnienie, obserwację obalającą wniosek i najprostszy sposób sprawdzenia go na dostępnych danych. Czego nie da się ustalić?";
  effect.Text=(p.operation??"Ślad wpisu Łosia  ·  wybierz Zbadaj zależności na zatrzymanej próbie.")+"\r\n\r\nZdarzenia Windows\r\n"+(x==null?"Skutek nieustalony.":x.impact)+"\r\n\r\nAlternatywa: planowa zmiana aktywności, wznowienie odczytu lub zmiana rytmu. Sprawdź dziennik pracy i czasy źródłowe. Powtórzenie przy ciągłym odczycie osłabia wyjaśnienie samą przerwą.\r\n\r\nBrak podstaw do ustalenia kolejności wewnątrz okna, sprawcy lub szkody.";
  trail.Text=x==null?"Wybierz sprawę.":entries.ContainsKey(x.id)?string.Join("\r\n",entries[x.id].Select(r=>r.utc+"   "+r.state+"\r\n"+r.text)):"Brak wpisów. Użyj przycisku Sprawa i notatka.";
  if(p.pairs!=null)foreach(var pair in p.pairs.Where(b=>b.windows!=null&&b.windows.Length>0)){
   var skipped=Enumerable.Range(pair.windows[0],p.number-pair.windows[0]).Except(pair.windows);
   proofBox.AppendText("\r\nR1 • "+String.Join(" + ",pair.sources.Select(j=>channelNames[j]))+
     " • przyjęte "+String.Join(", ",pair.windows)+" • pominięte trafienia "+String.Join(", ",skipped));
  }
  DescribeBase();strip.Invalidate();Journal.Log("Hunter","Szczegóły","OK",timer.ElapsedMilliseconds);
 }
 void OpenHunterCase(){
  if(selectedSignal==null){Say("Wybierz wskazanie z listy.");return;}
  Journal.Log("Hunter","Przejście do sprawy");rangeOnLeave=period.SelectedIndex;CaseFor(selectedSignal.number,selectedSignal.id);
  if(chosen!=null&&chosen.id==focusKey){cardTabs.SelectedIndex=2;noteInput.Focus();}
 }
 bool CanUse(List<Observation> rows){
  return rows!=null&&batch!=null&&referenceRun==batch.run&&rows.Count==20&&rows.All(p=>p.Full&&index.ContainsKey(p.number)&&
   p.number<focusNumber&&!marks.Contains(p.number)&&p.time==index[p.number].time&&p.counts.SequenceEqual(index[p.number].counts)&&
   (p.provenance??ReferenceContext(p))==ReferenceContext(index[p.number]))&&
   rows.Zip(rows.Skip(1),(a,b)=>a.number+1==b.number&&!index[b.number].broken).All(x=>x);
 }
 void PreviewBase(){
  if(selectedPoint==null)return;
  preview=batch.points.Where(p=>p.number<focusNumber).Reverse().Take(20).Reverse().Select(p=>
   new Observation{number=p.number,time=p.time,counts=p.counts.ToArray(),provenance=ReferenceContext(p)}).ToList();DescribeBase();
 }
 void DescribeBase(){
  baseBox.Text="R1 • porównanie średnich. Podgląd jest tymczasowy. Zatwierdzenie zapisuje zakres dla tej próby bez zmiany algorytmu i sygnałów. Wymaga 20 wcześniejszych kolejnych pełnych okien bez wskazań.\r\n";
  if(referenceError!="")baseBox.Text+=referenceError+"\r\n";
  if(preview!=null)baseBox.Text+=CanUse(preview)?Contrast(preview,"Projekt"):"Brak podstawy porównania dla projektu.\r\n";
  if(reference!=null&&selectedPoint!=null)baseBox.Text+=pausedReference?"Porównanie wstrzymane.":reference.Last().number>=focusNumber?"Wzorzec późniejszy od wyboru.":!CanUse(reference)?"Brak potwierdzenia wzorca. Sprawdź dane i zakres widoku.":Contrast(reference,"Zatwierdzony R1."+referenceVersion);
  if(referenceLog.Count>0)baseBox.AppendText("\r\n"+string.Join("\r\n",referenceLog.AsEnumerable().Reverse().Take(8)));
  if(selectedPoint!=null&&selectedPoint.hypothesis!=null)baseBox.AppendText("\r\n\r\n"+selectedPoint.hypothesis);
  baseBox.Select(0,0);baseBox.ScrollToCaret();
 }
 string Contrast(List<Observation> rows,string title){
  return title+" #"+rows.First().number+"–"+rows.Last().number+" • średnia / wybór\r\n"+string.Join("\r\n",channelNames.Select((n,j)=>n+"  "+rows.Average(p=>p.counts[j].Value).ToString("F1")+" / "+(selectedPoint.counts[j].HasValue?selectedPoint.counts[j].ToString():"brak")))+"\r\n";
 }
}
partial class Tray {
 void BenchmarkHunter(){
  if(!testing||Environment.GetEnvironmentVariable("MOON_CHECK_BENCH")!="1")return;
  if(File.ReadAllText(FileAt(@"runs\last.txt")).Trim()!="20000102T000000000000Z"||!File.Exists(FileAt("STOP")))throw new Exception("Synthetic benchmark only");
  var load=Stopwatch.StartNew();
  var measured=ReadBatch(4320,true);
  load.Stop();
  if(!measured.points.All(p=>p.hypothesis!=null&&p.hypothesis.Contains("S1  ·")&&p.operation!=null&&p.operation.Contains("J1  ·"))||!measured.points.Last().hypothesis.Contains("Próba H3"))throw new Exception("Missing forecast at scale");
  if(measured.points.Count!=4320)throw new Exception("Benchmark wymaga 4320 okien");
  batch=measured;OpenPage(HunterPage);var durations=new List<long>();
  for(int j=0;j<20;j++){var clock=Stopwatch.StartNew();RenderHunter();PerformLayout();durations.Add(clock.ElapsedMilliseconds);}
  durations.Sort();
  var folder=FileAt("validation");Directory.CreateDirectory(folder);
  File.WriteAllText(Path.Combine(folder,"benchmark.txt"),"windows=4320 load_and_replay_ms="+load.ElapsedMilliseconds+
   " renders=20 p50_ms="+durations[9]+" p95_ms="+durations[18]+" p99_ms="+durations[19]+" peak_ws="+Process.GetCurrentProcess().PeakWorkingSet64);
 }
 void CheckHunter(Batch measured){
  if(!testing)throw new InvalidOperationException();
  batch=measured;OpenPage(HunterPage);PerformLayout();
  if(batch.points.Count==0||cases.Count!=AllCases(batch).Count()||auditBox.Text.Length<50||strip.Width<200)throw new Exception("Hunter measurement");
  if(At(strip.Width-1).number!=batch.last||At(0).number!=batch.points.First().number)throw new Exception("Timeline endpoints");
  PickPoint(batch.points.Last());
  if(focusNumber!=batch.last||selectedPoint==null)throw new Exception("Timeline");
  if(File.Exists(FileAt("STOP"))&&Path.GetFileName(ReadRun())=="20000101T000000000000Z"){
   var studied=ReadBatch(120,true);
   var p=studied.points.Last();
   DescribePoint(p,null);
   if(!effect.Text.Contains("J1  ·")||!effect.Text.Contains("U1  ·  obie oceny")||!effect.Text.Contains("nieustalony")||!baseBox.Text.Contains("S1  ·"))throw new Exception("Missing semantic replay");
   DescribePoint(measured.points.Last(),null);
   if(effect.Text.Contains("J1  ·")||baseBox.Text.Contains("S1  ·"))throw new Exception("Stale semantic replay");
  }
  batch=new Batch{points=new List<Observation>(),run="sample",items=new List<Signal>()};RenderHunter();
  if(queue.Items.Count!=0||selectedPoint!=null||!hStatus.Text.Contains("Brak pomiaru"))throw new Exception("Empty view");
  var sample=new Signal{key="gap",rank=1,number=21,title="Test",time=DateTime.UtcNow.ToString("o"),sources=new[]{3},facts="Test",details="Test",step="Test"};
  var pts=Enumerable.Range(1,21).Select(n=>new Observation{number=n,time=DateTime.UtcNow.AddMinutes(n-21).ToString("o"),counts=new int?[]{1,0,0,n==21?(int?)null:0},prior=n-1,before=new[]{n-1,0,0,0},denied=new int[0],votes=new int?[]{null,-1},backlog=new int[0]}).ToList();
  batch=new Batch{run=Path.GetFileName(ReadRun()),points=pts,last=21,time=sample.time,items=new List<Signal>{sample},extra=new List<Signal>(),totals=new AuditTotals{valid=new int[2],lab=new int[2],match=new int[2]}};
  RenderHunter();PerformLayout();
  if(queue.Items.Count!=1||queue.SelectedItems.Count!=1||focusNumber!=21)throw new Exception("Select Hunter row");
  var bounds=queue.Items[0].Bounds;
  insights.SelectedIndex=3;
  typeof(Control).GetMethod("OnMouseClick",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance).Invoke(queue,new object[]{new MouseEventArgs(MouseButtons.Left,1,bounds.Left+6,bounds.Top+4,0)});
  if(insights.SelectedIndex!=0)throw new Exception("Hunter click");
  insights.SelectedIndex=1;
  typeof(Control).GetMethod("OnKeyDown",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance).Invoke(queue,new object[]{new KeyEventArgs(Keys.Enter)});
  if(insights.SelectedIndex!=0)throw new Exception("Hunter Enter");
  PreviewBase();if(!CanUse(preview))throw new Exception("Earlier baseline");
  TestReferences();
  hSource.SelectedIndex=1;if(queue.Items.Count!=0)throw new Exception("Source filter");
  hSource.SelectedIndex=4;hQuality.SelectedIndex=2;OpenHunterCase();
  if(current!=14||chosen!=sample||cardTabs.SelectedIndex!=2)throw new Exception("Trace to case");
  noteInput.Text="draft 14";OpenPage(HunterPage);OpenHunterCase();
  if(noteInput.Text!="draft 14"||hQuality.SelectedIndex!=2||chosen!=sample)throw new Exception("Lost draft");
  noteInput.Clear();Remember();hSource.SelectedIndex=0;hQuality.SelectedIndex=0;
  var other=new Signal{key="gap",rank=1,number=20,title="Test epizodu",time=pts[19].time,sources=new[]{3},facts="Test",details="Test",step="Test"};
  batch.items.Add(other);pts[19].counts[3]=null;
  batch.episodes=new List<Episode>{new Episode{key="gap",sources=new[]{3},first=20,last=21,windows=new[]{20,21}}};
  focusKey="";focusEpisode="";focusNumber=0;expandedEpisodes.Clear();RenderHunter();
  if(queue.Items.Count!=1||!(queue.Items[0].Tag is EpisodeRow))throw new Exception("Episode collapse");
  ToggleEpisode();if(queue.Items.Count!=3)throw new Exception("Episode expand");
  PickPoint(pts[19]);if(selectedSignal!=other||focusNumber!=20)throw new Exception("Episode timeline");
  ToggleEpisode();if(queue.Items.Count!=1)throw new Exception("Episode recollapse");

  OpenPage(0);
 }
}
