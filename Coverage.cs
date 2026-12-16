using System;
using System.Linq;
using System.Drawing;
using System.Windows.Forms;
using System.Collections.Generic;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;

static class CoveragePlan {
 public class Option {
  public string Source;
  public string[] Goals;
  public int Reads;
 }
 // Greedy marginal gain per nominal scheduled read. This is a proposal only.
 public static List<Option> Choose(IEnumerable<Option> candidates,IEnumerable<string> covered,int budget,int slots){
  var seen=new HashSet<string>(covered);var result=new List<Option>();
  while(slots-->0){
   var best=candidates.Where(x=>x.Reads>0&&x.Reads<=budget)
    .Select(x=>new{item=x,gain=x.Goals.Distinct().Count(g=>!seen.Contains(g))})
    .Where(x=>x.gain>0).OrderByDescending(x=>(double)x.gain/x.item.Reads)
    .ThenBy(x=>x.item.Source,StringComparer.Ordinal).FirstOrDefault();
   if(best==null)break;
   result.Add(best.item);seen.UnionWith(best.item.Goals);budget-=best.item.Reads;
  }
  return result;
 }
 public static List<Option> JointPlan(IEnumerable<Option> candidates,IEnumerable<string> covered,int budget,int slots,string[] pair,int reward){
  var pool=candidates.GroupBy(p=>p.Source).Select(g=>g.First()).Where(p=>p.Reads>0&&p.Reads<=budget).OrderBy(p=>p.Source,StringComparer.Ordinal).ToList();
  var seen=new HashSet<string>(covered);
  var best=new List<Option>();
  if(slots<=0||pool.Count==0)return best;
  if(pool.Count>16){
   // Deterministic bundle search. A lone input earns no reward for a joint goal.
   while(best.Count<slots){
    int gain=0,priceNow=0;
    Option[] winner=null;
    Action<Option[]> compare=group=>{
     if(best.Count+group.Length>slots)return;
     int cost=group.Sum(g=>g.Reads);
     if(cost>budget)return;
     var change=new HashSet<string>(group.SelectMany(g=>g.Goals));
     change.ExceptWith(seen);
     int value=change.Count(g=>!pair.Contains(g));
     if(!pair.All(seen.Contains)&&pair.All(g=>seen.Contains(g)||change.Contains(g)))value+=reward;
     if(value<=0)return;
     long delta=(long)value*priceNow-(long)gain*cost;
     if(winner==null||delta>0||delta==0&&cost<priceNow){winner=group;gain=value;priceNow=cost;}
    };
    foreach(var item in pool)compare(new[]{item});
    var eligible=pool.Where(p=>p.Goals.Any(g=>pair.Contains(g)&&!seen.Contains(g))).ToList();
    for(int i=0;i<eligible.Count;i++)for(int j=i+1;j<eligible.Count;j++)compare(new[]{eligible[i],eligible[j]});
    if(winner==null)break;
    foreach(var item in winner){best.Add(item);seen.UnionWith(item.Goals);pool.Remove(item);}
    budget-=priceNow;
   }
   return best;
  }
  int score=0,price=0;
  Action<int,int,List<Option>> visit=null;
  visit=(start,cost,chosen)=>{
   var fields=new HashSet<string>(seen);
   foreach(var p in chosen)fields.UnionWith(p.Goals);
   int value=fields.Count(g=>!seen.Contains(g)&&!pair.Contains(g))+(pair.All(fields.Contains)&&!pair.All(seen.Contains)?reward:0);
   if(value>score||value==score&&cost<price){best=chosen.ToList();price=cost;score=value;}
   if(chosen.Count==slots)return;
   for(int j=start;j<pool.Count;j++){
    var p=pool[j];if(cost+p.Reads>budget)continue;
    chosen.Add(p);visit(j+1,cost+p.Reads,chosen);chosen.RemoveAt(chosen.Count-1);
   }
  };
  visit(0,0,new List<Option>());return best;
 }
 public static bool Confirmed(A source){
  return source!=null&&source.Count>=5&&source[0]!=null&&Equals(source[4],true);
 }
 public static HashSet<int> Reach(List<Rule> rules){
  var used=new HashSet<int>{rules.Count-1};
  for(int j=rules.Count-1;j>=0;j--)if(used.Contains(j))used.UnionWith(rules[j].Inputs);
  return used;
 }
 public static void Check(){
  var pair=new[]{"A","B"};
  var choice=JointPlan(new[]{"C","A","B"}.Select(x=>new Option{Source=x,Goals=new[]{x},Reads=1}),new string[0],2,2,pair,3);
  if(!choice.Select(o=>o.Source).SequenceEqual(pair))throw new Exception("Wspólny cel");
  if(JointPlan(choice,new string[0],1,2,pair,3).Count!=0)throw new Exception("Niepełny dowód");
  var wide=Enumerable.Range(0,20).Select(j=>new Option{Source="pair"+j,Goals=new[]{pair[j%2]},Reads=2}).ToList();
  if(JointPlan(wide,new string[0],3,2,pair,3).Count!=0)throw new Exception("Partial pair credited above capacity");
  var joint=JointPlan(wide,new string[0],4,2,pair,3);
  if(joint.Count!=2||joint.Sum(o=>o.Reads)>4||joint.SelectMany(o=>o.Goals).Distinct().Count()!=2)throw new Exception("Missed complete pair");
  if(JointPlan(wide,new[]{"A"},2,1,pair,3).Single().Goals[0]!="B")throw new Exception("Existing evidence was ignored");
  if(JointPlan(wide,new string[0],4,0,pair,3).Count!=0)throw new Exception("No capacity");
  var a=new Option{Source="A",Goals=new[]{"a","b"},Reads=120};
  var b=new Option{Source="B",Goals=new[]{"b"},Reads=90};
  var c=new Option{Source="C",Goals=new[]{"c"},Reads=120};
  var pool=new[]{b,c,a};
  if(!Choose(pool,new string[0],240,2).SequenceEqual(new[]{a,c})||
    Choose(pool,new[]{"a","b"},119,3).Count!=0||Choose(pool,new string[0],500,0).Count!=0||
    Choose(pool,new string[0],500,1).Count!=1)throw new Exception("Budget or duplicate coverage");
  if(Confirmed(new A{1,1,1,"",false})||Confirmed(new A{null,1,1,"",true})||
   !Confirmed(new A{0,1,1,"",true}))throw new Exception("Stale or empty coverage");
  var graph=Engine.Default();graph.Add(new Rule("Test",3,1,0){Channel=0,Event=10});
  if(!Reach(graph).SetEquals(new[]{0,graph.Count-1}))throw new Exception("Reachability");
 }
}
partial class Studio {
 Panel coverage;
 ListView coverageList;
 TextBox coverageDetail;
 Label coverageSummary;
 NumericUpDown readBudget;
 static readonly Dictionary<string,string[]> goals=new Dictionary<string,string[]>(StringComparer.OrdinalIgnoreCase){
  {"WindowsUpdateClient",new[]{"aktualizacje"}},
  {"CodeIntegrity",new[]{"integralność kodu"}},
  {"GroupPolicy",new[]{"stosowanie zasad"}},
  {"Windows Firewall With Advanced Security/Firewall",new[]{"zmiany zapory"}},
  {"User Profile Service",new[]{"ładowanie profilu"}},
  {"TaskScheduler",new[]{"zadania harmonogramu"}},
  {"DNS-Client",new[]{"rozwiązywanie nazw"}},
  {"PowerShell",new[]{"automatyzacja PowerShell"}},
  {"WMI-Activity",new[]{"operacje WMI"}},
  {"NetworkProfile",new[]{"zmiany profilu sieci"}},
  {"Ntfs",new[]{"stan systemu plików"}},
  {"Kernel-PnP/Device Management",new[]{"zmiany urządzeń"}},
  {"Hyper-V-VmSwitch-Operational",new[]{"przełącznik wirtualny"}},
  {"AppModel-Runtime/Admin",new[]{"uruchamianie aplikacji pakietowych"}},
  {"Security-Mitigations/KernelMode",new[]{"mitygacje jądra"}}
 };
 class CoverageRow {public string Key,Detail;public Feed Feed;public int Channel=-1,Event=-1;}
 void InitCoverage(){
  coverage=new Panel{Dock=DockStyle.Fill,BackColor=bg,Visible=false};
  pages[2].Controls.Add(coverage);
  coverageList=new DetailTable{Dock=DockStyle.Fill,View=View.Details,FullRowSelect=true,MultiSelect=false,HideSelection=false,BackColor=card,ForeColor=fg,BorderStyle=BorderStyle.None};
  foreach(var pair in new[]{Tuple.Create("Wniosek",175),Tuple.Create("Kanał lub grupa ID / poziom",365),Tuple.Create("Dowody",180),Tuple.Create("Droga do wyniku",250)})coverageList.Columns.Add(pair.Item1,pair.Item2);
  coverage.Controls.Add(coverageList);
  coverageDetail=new TextBox{ReadOnly=true,Multiline=true,Height=118,Dock=DockStyle.Bottom,ScrollBars=ScrollBars.Vertical,BackColor=card,ForeColor=fg};
  coverage.Controls.Add(coverageDetail);
  coverageSummary=Line("",55,accent);coverage.Controls.Add(coverageSummary);
  var bar=Bar(50);readBudget=Num(0,28800,1440);readBudget.Width=75;
  Add(bar,Btn("Wróć do grafu",()=>coverage.Hide()),"Dodatkowe odczyty/h",readBudget,Btn("Przelicz plan",RefreshCoverage),Btn("Pokaż źródło",CoverageSource),Btn("Szkic reguły",DraftCoverage));coverage.Controls.Add(bar);
  coverageList.SelectedIndexChanged+=(s,e)=>{var x=SelectedCoverage();coverageDetail.Text=x==null?"":x.Detail;};
  coverageList.DoubleClick+=(s,e)=>CoverageSource();
  coverageList.KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Enter){e.SuppressKeyPress=true;CoverageSource();}else if(e.KeyCode==Keys.Escape)coverage.Hide();};
 }
 CoverageRow SelectedCoverage(){return coverageList.SelectedItems.Count==1?(CoverageRow)coverageList.SelectedItems[0].Tag:null;}
 void CoverageSource(){
  var x=SelectedCoverage();if(x==null)return;
  if(x.Channel<0&&x.Feed==null){coverageDetail.Text=x.Detail;return;}
  if(x.Feed==null){source.SelectedIndex=x.Channel;Page(0);return;}
  foreach(ListViewItem it in liveList.Items)if(it.Tag==x.Feed){Page(1);it.Selected=true;it.EnsureVisible();liveList.Focus();return;}
  coverageDetail.Text="Źródło poza bieżącym katalogiem.";
 }
 void DraftCoverage(){
  var x=SelectedCoverage();if(x==null)return;
  if(x.Channel<0&&x.Feed==null){coverageDetail.Text=x.Detail;return;}
  if(x.Feed!=null&&!x.Feed.On){coverageDetail.Text="Najpierw oceń dostęp i koszt w Adaptacji. Źródło pozostaje wyłączone.";return;}
  if(x.Feed==null&&(x.Event<=0||x.Event>65535)){coverageDetail.Text="Wybierz konkretną grupę z ID od 1 do 65535. ID 0 w edytorze oznacza wszystkie zdarzenia.";return;}
  if(!LeaveEditor())return;
  Refill(-1);op.SelectedIndex=x.Feed==null?3:6;num.Value=0;
  if(x.Feed!=null){supp.SelectedItem=x.Feed.Name;name.Text="Próba źródła "+rules.Count;}
  else{inputs.SetItemChecked(x.Channel,true);id.Value=x.Event;name.Text="K"+(x.Channel+1)+" ID "+x.Event+" próba "+rules.Count;}
  Page(3);footer.Text="Szkic obecności (≤ 0, wszystkie poziomy). Po przeliczeniu ostatni węzeł staje się wynikiem symulacji.";
 }
 void RefreshCoverage(){
  var prior=SelectedCoverage();string key=prior==null?"":prior.Key;
  coverageList.BeginUpdate();
  try{
   coverageList.Items.Clear();coverageDetail.Clear();
   if(rows.Count==0){coverageSummary.Text="Brak pomiarów w zakresie.";return;}
   if(window.SelectedIndex<0){coverageSummary.Text="Okno poza zakresem. Poszerz zakres albo wybierz Najnowsze.";return;}
   int end=rows.Count-1-window.SelectedIndex;
   var sample=rows.Cast<A>().Take(end+1).ToList();
   var used=CoveragePlan.Reach(rules);var reachable=used.Select(i=>rules[i]).ToList();
   int groups=0,linked=0;
   for(int j=0;j<4;j++){
    var cells=sample.Select(r=>(A)((A)r[2])[j]).ToList();
    var good=cells.Where(c=>(string)c[0]=="OK").ToList();
    var missing=sample.Where(r=>(string)((A)((A)r[2])[j])[0]!="OK").Select(r=>"#"+r[0]).ToList();
    string path=used.Contains(j)?"K"+(j+1)+" → "+Engine.Key(rules.Count-1):"poza wynikiem";
    AddCoverage(missing.Count>0?"Luka pomiaru":"Pełne odczyty",Engine.Names[j],good.Count+"/"+sample.Count+" pełnych",path,new CoverageRow{Channel=j,Key="K"+j,Detail="Pełne zero i brak danych są rozdzielone. Niepełne okna: "+(missing.Count==0?"brak":string.Join(", ",missing))+"\r\nStatus kanału opisuje odczyt. Poniżej są grupy z pełnych okien. ID i poziom bez dostawcy nie identyfikują jednoznacznie typu zdarzenia."});
    foreach(var g in good.SelectMany(c=>(D)c[2]).GroupBy(v=>v.Key).OrderByDescending(g=>g.Count())){
     int eventId;if(!int.TryParse(g.Key.Split('/')[0],out eventId))continue;
     bool exact=eventId>0&&reachable.Any(q=>q.Op==3&&q.Channel==j&&q.Event==eventId);
     bool total=reachable.Any(q=>q.Op==3&&q.Channel==j&&q.Event==0);
     groups++;if(exact)linked++;
     var windows=sample.Where(r=>{var c=(A)((A)r[2])[j];return (string)c[0]=="OK"&&((D)c[2]).ContainsKey(g.Key);}).Select(r=>"#"+r[0]);
     AddCoverage(exact?"Reguła ID":total?"Tylko suma":"Do oceny",Engine.Names[j]+"  "+g.Key,g.Count()+"/"+good.Count+" okien",exact?"ID → wynik":total?"Suma → wynik":"Brak jawnej reguły ID",new CoverageRow{Channel=j,Event=eventId,Key=j+"|"+g.Key,Detail="Okna: "+string.Join(", ",windows)+"\r\nPropozycja: kanał → licznik ID → reguła obecności → porównanie z projektem. Próg 0 służy wyłącznie do symulacji. Priorytet modeli i Alerty mogą korzystać z grupy osobno. Sprawdź dostawcę i znaczenie w Dziennikach Windows."});
    }
   }
   int full=sample.Count(r=>((A)r[2]).Cast<A>().All(c=>(string)c[0]=="OK"));
   int repeats=sample.GroupBy(r=>string.Join("|",((A)r[2]).Cast<A>().Select(c=>(string)c[0]+"/"+Convert.ToString(c[1])))).Where(g=>g.Count()>1).Sum(g=>g.Count());
   AddCoverage("Brak powiązania","Kto wykonał czynność?",repeats+"/"+sample.Count+" powtórzeń","Wykonawca nieustalony",
    new CoverageRow{Key="goal-actor",Detail="Powtórzenia to okna o takich samych stanach i licznikach kanałów. Również unikalny licznik nie rozróżnia człowieka i agenta.\r\nPotrzebne są odrębne dowody inicjatora, wykonawcy i skutku powiązane jednym kluczem czynności. Bez nich reguła ID nie identyfikuje autora.\r\nPorównaj z niezależnym rejestrem dopiero po utrwaleniu oceny. Nie gromadź treści zadań. Koszt i retencja tego pomiaru pozostają do oceny."});
   int writes=sample.Count(r=>(int)r[6]==1&&(string)r[7]=="ALLOW");
   AddCoverage("Częściowe","Czy operacja miała skutek?",writes+" wpisów","Tylko rejestr próby",
    new CoverageRow{Key="goal-effect",Detail="Potwierdzony wpis w rejestrze oznacza zgodność śladu decyzji i odczytu zwrotnego. Pełne okna "+full+"/"+sample.Count+".\r\nDopuszczenie operacji i późniejsza zmiana obiektu to oddzielne fakty. Wymagaj czasu zakończenia i niezależnej informacji o stanie obiektu. Gdy oba odczyty zależą od tego samego kanału, wspólna luka pozostaje."});
   var active=feeds.Where(f=>f.On).ToList();
   var confirmed=active.Where(f=>{
    object value;return ((D)sample.Last()[14]).TryGetValue(f.Name,out value)&&CoveragePlan.Confirmed((A)value);
   }).ToList();
   var plan=CoveragePlan.JointPlan(feeds.Where(f=>!f.On&&goals.ContainsKey(Short(f.Name))).Select(f=>new CoveragePlan.Option{Source=f.Name,Goals=goals[Short(f.Name)],Reads=(int)Math.Ceiling(3600.0/(f.Auto?f.Fast:f.Normal))}),confirmed.Where(f=>goals.ContainsKey(Short(f.Name))).SelectMany(f=>goals[Short(f.Name)]),(int)readBudget.Value,24-active.Count,new[]{"automatyzacja PowerShell","operacje WMI"},3);
   foreach(var f in feeds.Where(f=>f.On||goals.ContainsKey(Short(f.Name))).OrderByDescending(f=>f.On).ThenBy(f=>f.Name)){
    string[] why;bool known=goals.TryGetValue(Short(f.Name),out why);
    var pick=plan.FirstOrDefault(x=>x.Source==f.Name);
    int n=sample.Count(r=>{object v;return ((D)r[14]).TryGetValue(f.Name,out v)&&CoveragePlan.Confirmed((A)v);});
    bool connected=reachable.Any(q=>q.Op==6&&q.FeedName==f.Name);
    object detail;
    string interval=sample.Last().Count>15&&((D)sample.Last()[15]).TryGetValue(f.Name,out detail)?
     "Wewnątrz "+(((D)detail)["inner"]??"—")+" • brzeg "+(((D)detail)["edge"]??"—")+" • "+((D)detail)["quality"]+" • czas odczytów "+(((D)detail)["cost_ms"]??"—")+" ms":"Brak odcinka";
    int cost=(int)Math.Ceiling(3600.0/(f.Auto?f.Fast:f.Normal));
    AddCoverage(f.On?(n==0?"Brak próbek":connected?"W projekcie":"Połącz z grafem"):pick!=null?"Propozycja planu":"Wyłączony w Łosiu",Short(f.Name),n+"/"+sample.Count+" potwierdzonych",connected?"Licznik → wynik":"Poza wynikiem",new CoverageRow{Feed=f,Key=f.Name,Detail=interval+"\r\n"+f.Name+" • "+(f.On?f.State+" "+f.Why:"odczyt wyłączony")+"\r\nCel: "+(known?string.Join(", ",why):"do określenia")+" → świeży licznik → reguła → wynik projektu. Koszt planowy do "+cost+" odczytów/h przy najkrótszym ustawionym odstępie. Sprawdź możliwość odczytu i przydatność przed włączeniem.\r\nWliczono wyłącznie świeże odczyty z potwierdzeniem zapisu dla tej próby. To nie gwarantuje ciągłości całego przedziału. Reguła dodatkowa ocenia sumę, nie osobne ID."});
   }
   coverageSummary.Text="Do "+window.Text+"   •   jawna reguła ID w wyniku dla "+linked+"/"+groups+" grup   •   dodatkowe potwierdzone "+confirmed.Count+" / aktywne "+active.Count+"/"+feeds.Count+" w katalogu Łosia\r\nPlan: "+plan.Count+" źródeł, do "+plan.Sum(x=>x.Reads)+" odczytów/h. Para PowerShell + WMI ma wagę 3 tylko w komplecie. To propozycja.";
   var selected=coverageList.Items.Cast<ListViewItem>().FirstOrDefault(i=>((CoverageRow)i.Tag).Key==key);
   if(selected==null&&key==""&&coverageList.Items.Count>0)selected=coverageList.Items[0];if(selected!=null){selected.Selected=true;selected.EnsureVisible();coverageDetail.Text=((CoverageRow)selected.Tag).Detail;}
  }finally{coverageList.EndUpdate();}
 }
 void AddCoverage(string status,string label,string evidence,string path,CoverageRow data){
  coverageList.Items.Add(new ListViewItem(new[]{status,label,evidence,path}){Tag=data,ForeColor=status=="Luka pomiaru"||status=="Propozycja planu"?gold:fg});
 }
}
partial class Studio {
 string TraceResult(Engine model,int pos){
  var rows=model.source;pos+=model.offset;var result=new List<string>();var visited=new HashSet<string>();
  Action<int,int,string> walk=null;
  walk=(node,i,path)=>{
   if(result.Count>=12||!visited.Add(node+"@"+i))return;
   var q=model.rules[node];var row=(A)rows[i];
   var here=path+Engine.Key(node);
   if(q.Op==2){
    int seen=0;
    for(int k=i;k>=0&&seen<q.N;k--){
     var past=(A)rows[k];
     if(k<i){
      var next=(A)rows[k+1];var seconds=(DateTime.Parse((string)next[1])-DateTime.Parse((string)past[1])).TotalSeconds;
      if((int)next[0]!=(int)past[0]+1||seconds<=0||seconds>90){result.Add(here+" → przerwa przed #"+next[0]);return;}
     }
     seen++;
     if(model.all[k][q.Inputs[0]]!=1)walk(q.Inputs[0],k,here+" → ");
    }
    if(seen<q.N)result.Add(here+" → zakres zawiera "+seen+"/"+q.N+" potrzebnych okien");
    return;
   }
   if(q.Op==5&&model.all[i][node]==0){result.Add(here+" → różne wyniki "+Engine.Key(q.Inputs[0])+" i "+Engine.Key(q.Inputs[1]));}
   if(q.Op<0||q.Op==3||q.Op==6){
    result.Add(here+" "+q.Name+" #"+row[0]+" • "+(node<4?((A)((A)row[2])[node])[0].ToString():Engine.States[model.all[i][node]+1]));return;
   }
   foreach(int parent in q.Inputs)if(model.all[i][parent]!=1)walk(parent,i,here+" → ");
  };
  if(model.all[pos].Last()==1)return "spełniony";
  walk(model.rules.Count-1,pos,"");
  return string.Join(" | ",result)+(result.Count>=12?" …":"");
 }
}
