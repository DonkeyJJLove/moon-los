using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Diagnostics;
using System.Collections.Generic;
using System.Windows.Forms;
using System.Web.Script.Serialization;
using System.Threading.Tasks;
using System.Security.Cryptography;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;
partial class Studio:UserControl {
 static string root=AppDomain.CurrentDomain.BaseDirectory,dir=Path.Combine(root,"model-local");
 static Color bg=Color.FromArgb(11,23,35),fg=Color.WhiteSmoke,accent=Color.Turquoise,gold=Color.FromArgb(255,195,102),muted=Color.LightSteelBlue,card=Color.FromArgb(23,42,61);
 JavaScriptSerializer js=new JavaScriptSerializer{MaxJsonLength=96000000};
 List<Panel> pages=new List<Panel>();List<Button> tabs=new List<Button>();
 Label footer,headline,score,channelSummary;ComboBox range,window,source,op,supp,versions,which;
 ListView history,proof;Map map=new Map();TextBox report,name;CheckedListBox inputs;
 NumericUpDown num,id;
 List<Rule> rules=Engine.Default(),baseline=Engine.Default();Engine engine;
 TreeView tree=new TreeView{Dock=DockStyle.Fill,Visible=false,HideSelection=false,BorderStyle=BorderStyle.None,AccessibleName="Drzewo źródeł i reguł"};
 Panel detailPanel;
 Label nodeHeader;
 CheckBox onlyChanges=new CheckBox{Text="Tylko zmiany",AutoSize=true};
 void Graph(){
  var host=pages[2];
  host.Controls.Add(map);host.Controls.Add(tree);
  tree.AfterSelect+=(s,e)=>{if(e.Node!=null&&e.Node.Tag is int)SelectNode((int)e.Node.Tag);};
  detailPanel=new Panel{Name="panel",Padding=new Padding(16),Width=320,Dock=DockStyle.Right};
  host.Controls.Add(detailPanel);
  report=new TextBox{Dock=DockStyle.Fill,ReadOnly=true,Multiline=true,BackColor=card,ForeColor=fg,ScrollBars=ScrollBars.Vertical,AccessibleName="Warunek, dowody i wynik"};
  detailPanel.Controls.Add(report);
  nodeHeader=Line("Wybierz węzeł",40,fg);nodeHeader.Font=new Font(Skin.Family,13,FontStyle.Bold);detailPanel.Controls.Add(nodeHeader);
  var actions=Bar(84);actions.Dock=DockStyle.Bottom;
  Add(actions,Btn("Edytuj",()=>{if(!LeaveEditor())return;Refill(map.selected);Page(3);}),
    Btn("Źródło",()=>{if(map.selected<4){source.SelectedIndex=map.selected;Page(0);}else Page(1);}),
    Btn("Oceny okna",()=>{if(window.SelectedIndex>=0)OnRow((int)((A)rows[rows.Count-1-window.SelectedIndex])[0]);}),
    Btn("Nowa relacja",()=>{if(!LeaveEditor())return;Refill(-1);Page(3);}));
  detailPanel.Controls.Add(actions);
  host.SizeChanged+=(s,e)=>{
   bool wide=host.ClientSize.Width>=1040;
   detailPanel.Dock=wide?DockStyle.Right:DockStyle.Bottom;
   if(wide)detailPanel.Width=Math.Min(416,host.ClientSize.Width/4+20);
   else detailPanel.Height=Math.Min(182,Math.Max(132,host.Height/3));
   actions.Dock=wide?DockStyle.Bottom:DockStyle.Right;
   if(!wide)actions.Width=Math.Min(245,host.ClientSize.Width/3);else actions.Height=92;
   map.Arrange();
  };
  map.pick=SelectNode;
  var m=Bar(48);
  Add(m,Btn("Dopasuj",()=>map.Zoom(0)),Btn("−",()=>map.Zoom(-15)),Btn("100%",()=>map.Zoom(100)),Btn("+",()=>map.Zoom(15)),
    Btn("Ścieżka dowodu",()=>{map.pathOnly=!map.pathOnly;map.Arrange();}),
    Btn("Drzewo / graf",()=>{tree.Visible=!tree.Visible;map.Visible=!tree.Visible;if(tree.Visible)tree.Focus();else map.Focus();}),
    Btn("Pokrycie i plan",()=>{coverage.Show();coverage.BringToFront();RefreshCoverage();}),
    Btn("WWW",()=>{webView.Show();webView.BringToFront();RefreshWeb();}));
  host.Controls.Add(m);InitCoverage();InitWeb();
 }
 void DrawTree(){
  tree.BeginUpdate();tree.Nodes.Clear();
  for(int j=0;j<engine.rules.Count;j++){
   var q=engine.rules[j];
   TreeNode n=tree.Nodes.Add(Engine.Key(j)+"   "+q.Name+"   ·   "+Engine.Formula(q));n.Tag=j;
   foreach(int parent in q.Inputs)n.Nodes.Add(Engine.Key(parent)+"   "+engine.rules[parent].Name).Tag=parent;
  }
  tree.EndUpdate();
 }
 A rows=new A();bool updating,busy;Timer refresh=new Timer{Interval=15000};
 static Label Line(string t,int h,Color c){return new Label{Text=t,Dock=DockStyle.Top,Height=h,ForeColor=c,TextAlign=ContentAlignment.MiddleLeft,AutoEllipsis=true};}
 static FlowLayoutPanel Bar(int h){return new FlowLayoutPanel{Height=h,Dock=DockStyle.Top,AutoScroll=true,BackColor=bg};}
 static ComboBox Combo(int w,params string[] items){var c=new Picker{Width=w,DropDownStyle=ComboBoxStyle.DropDownList,DropDownWidth=Math.Max(270,w),Margin=new Padding(5,7,5,4)};c.Items.AddRange(items);if(items.Length>0)c.SelectedIndex=0;return c;}
 static CheckBox Toggle(string t){return new CheckBox{Text=t,AutoSize=true,Margin=new Padding(6,10,6,4)};}
 static NumericUpDown Num(int a,int b,int x){return new NumericUpDown{Minimum=a,Maximum=b,Value=x,Width=75,Margin=new Padding(4,7,4,4)};}
 static Button Btn(string t,Action act){var b=new Button{Text=t,AutoSize=true,Height=33,FlatStyle=FlatStyle.Flat,ForeColor=fg,BackColor=card,Cursor=Cursors.Hand,Padding=new Padding(5,2,5,2)};b.FlatAppearance.BorderColor=Color.FromArgb(49,83,104);b.Click+=(s,e)=>{try{act();}catch(Exception ex){MessageBox.Show(ex.Message);}};return b;}
 static void Add(Control p,params object[] list){foreach(var o in list)p.Controls.Add(o as Control??new Label{Text=o.ToString(),AutoSize=true,Margin=new Padding(4,10,3,3),ForeColor=muted});}
 static ListView Grid(params string[] cols){var l=new DetailTable{View=View.Details,Dock=DockStyle.Fill,FullRowSelect=true,MultiSelect=false,HideSelection=false,ForeColor=fg,BackColor=card,BorderStyle=BorderStyle.None};foreach(var c in cols){var f=c.Split('|');l.Columns.Add(f[0],int.Parse(f[1]));}return l;}
 readonly Dictionary<string,string> originals=new Dictionary<string,string>();
 bool projectDirty;
 List<Rule> previousRules;
 public bool HasProjectDraft(){CaptureDraft();return feedDrafts.Count>0||projectDirty||ruleEdited;}
 void Track(string file){
  var dest=Path.Combine(dir,file);
  originals[file]=File.Exists(dest)?File.ReadAllText(dest):null;
 }
 void Save(string file,object data){
  string dest=Path.Combine(dir,file),tmp=dest+"."+Guid.NewGuid().ToString("N")+".tmp";
  string expected,content=js.Serialize(data);
  originals.TryGetValue(file,out expected);
  try{
   using(var stream=new FileStream(tmp,FileMode.CreateNew,FileAccess.Write,FileShare.None))
   using(var writer=new StreamWriter(stream)){writer.Write(content);writer.Flush();stream.Flush(true);}
   if(File.ReadAllText(tmp)!=content)throw new IOException("Nie potwierdzono zapisu szkicu.");
   if((File.Exists(dest)?File.ReadAllText(dest):null)!=expected)throw new IOException("Konflikt wersji. Plik zmienił się poza edytorem. Szkic pozostał w pamięci.");
   if(expected!=null){
    string backup=tmp+".bak";File.Replace(tmp,dest,backup);
    if(File.ReadAllText(backup)!=expected||File.ReadAllText(dest)!=content){
     if(File.ReadAllText(dest)==content)File.Replace(backup,dest,null);
     throw new IOException("Zmiana równoległa. Sprawdź kopię ustawień.");
    }
    try{File.Delete(backup);}catch(IOException){}
   }else File.Move(tmp,dest);
   if(File.ReadAllText(dest)!=content)throw new IOException("Nie potwierdzono nowej wersji.");
   originals[file]=content;
  }finally{if(File.Exists(tmp))File.Delete(tmp);}
  Journal.Log("Konfiguracja",file=="sources.json"?"Źródła":"Zapis modelu");
 }
 bool ruleEdited,editing;
 int editedIndex;
 void RefreshEditor(int j){
  editing=true;try{Edit(j);editedIndex=which.SelectedIndex;ruleEdited=false;}finally{editing=false;}
 }
 bool LeaveEditor(){return !ruleEdited||MessageBox.Show("Odrzucić niezastosowane pola reguły?", "Szkic",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes;}
 void Page(int i){if(OnPage!=null){OnPage(i);return;}Navigate(i);}
 public void Navigate(int i){if(i!=2&&coverage!=null)coverage.Hide();if(i!=2&&webView!=null)webView.Hide();for(int j=0;j<pages.Count;j++){pages[j].Visible=i==j;tabs[j].ForeColor=j==i?accent:fg;tabs[j].BackColor=j==i?Color.FromArgb(29,70,83):card;}pages[i].BringToFront();}
 void ShowChannels(){
  if(rows.Count==0){history.Items.Clear();channelSummary.Text="Brak pomiarów";return;}
  int k=source.SelectedIndex,good=0,total=0;
  history.BeginUpdate();history.Items.Clear();
  for(int j=rows.Count-1;j>=0;j--){
   A r=(A)rows[j];A c=(A)((A)r[2])[k];if((string)c[0]=="OK")good++;total+=(int)(c[1]??0);
   var it=new ListViewItem(new[]{r[0].ToString(),Local(r),c[0].ToString(),c[3].ToString(),(c[1]??"—").ToString(),c[4]+" "+string.Join("    ",((D)c[2]).Select(x=>x.Key+" × "+x.Value))});it.Tag=j;if((string)c[0]!="OK")it.ForeColor=gold;history.Items.Add(it);
  }
  history.EndUpdate();
  int zero=0,streak=0,lastGood=0;
  A prev=null;
  foreach(A r in rows){
   A c=(A)((A)r[2])[k];
   if(prev!=null){
    double span=(DateTime.Parse((string)r[1])-DateTime.Parse((string)prev[1])).TotalSeconds;
    if((int)r[0]!=(int)prev[0]+1||span<=0||span>90)streak=0;
   }
   if((string)c[0]=="OK"){if((int)c[1]==0)zero++;lastGood=(int)r[0];streak++;}else streak=0;
   prev=r;
  }
  channelSummary.Text=source.Text+"   ·   pełne "+good+" / "+rows.Count+"   ·   zera "+zero+"   ·   braki "+(rows.Count-good)+"   ·   ostatni sukces "+(lastGood>0?"#"+lastGood:"—")+"   ·   seria "+Math.Min(3,streak)+"/3   ·   zdarzenia "+total+"   ·   należne wg harmonogramu w diagnostyce";

 }
 string Local(A r){return DateTime.Parse((string)r[1]).ToLocalTime().ToString("dd.MM HH:mm:ss");}
 void SelectNode(int k){
  if(engine==null||rows.Count==0||window.SelectedIndex<0){
   map.index=-1;map.Invalidate();report.Text=held==0?"Brak pomiarów":"Przypięte okno poza zakresem";return;
  }
  int i=Math.Max(0,rows.Count-1-Math.Max(0,window.SelectedIndex));map.index=i;map.selected=k;map.Arrange();nodeHeader.Text=Engine.Key(k)+"   "+rules[k].Name;
  int yes=engine.val.Count(v=>v[k]==1),no=engine.val.Count(v=>v[k]==0);
  var outputs=rules.Select((q,j)=>q.Inputs.Contains(k)?Engine.Key(j)+" "+q.Name:null).Where(x=>x!=null);
  var row=(A)rows[i];
  report.Text="Okno #"+row[0]+"   ·   "+Engine.States[engine.val[i][k]+1]+"\r\n\r\n"+engine.why[i][k]+
   "\r\n\r\nWYNIK W ZAKRESIE\r\nTak  "+yes+"     Nie  "+no+"     Brak  "+(rows.Count-yes-no)+
   "\r\n\r\nZALEŻNE WĘZŁY\r\n"+(outputs.Any()?string.Join("\r\n",outputs):"Wynik końcowy")+
   "\r\n\r\nŚLAD WYNIKU\r\n"+TraceResult(engine,i)+"\r\n\r\nLinia ciągła prowadzi od wejść. Przerywana wskazuje skutki. Graf nie ustala kolejności zdarzeń.";
  if(row.Count>15){
   var parts=((D)row[15]).Where(x=>((D)x.Value)["inner"]!=null&&Convert.ToInt32(((D)x.Value)["inner"])>0);
   foreach(var p in parts){var d=(D)p.Value;report.AppendText("\r\n"+Short(p.Key)+"   wewnątrz "+d["inner"]+", ostatnio "+d["last"]+" · "+d["quality"]);}
   report.Select(0,0);report.ScrollToCaret();
  }
 }
 void Play(){
  if(rows.Count>0&&Needed()>contextLoaded){headline.Text="Ładowanie wcześniejszych okien…";UpdateRows();return;}
  engine=new Engine(rules,rows,HiddenRows);var orig=new Engine(baseline,rows,HiddenRows);
  map.model=engine;map.Arrange();DrawTree();int diff=0,yes=0,no=0;
  proof.BeginUpdate();proof.Items.Clear();
  for(int j=rows.Count-1;j>=0;j--){
   var r=(A)rows[j];int a=orig.val[j].Last(),b=engine.val[j].Last();if(a!=b)diff++;if(b==1)yes++;if(b==0)no++;
   if(onlyChanges.Checked&&a==b)continue;
   var item=new ListViewItem(new[]{r[0].ToString(),Local(r),Engine.States[a+1],Engine.States[b+1],TraceResult(engine,j),r[7]+" / "+r[8]});item.ToolTipText="Baza: "+TraceResult(orig,j)+"  /  Projekt: "+item.SubItems[4].Text;item.Tag=j;if(a!=b)item.ForeColor=accent;else if(b<0)item.ForeColor=gold;proof.Items.Add(item);
  }
  proof.EndUpdate();score.Text="Wynik ostatniego węzła   •   "+rules.Last().Name+"    /    TAK "+yes+"    NIE "+no+"    BRAK "+(rows.Count-yes-no)+"    /    zmiany względem bazy "+diff;
  SelectNode(Math.Min(map.selected,rules.Count-1));ShowChannels();if(coverage!=null&&coverage.Visible)RefreshCoverage();
 }
 volatile string testReadPhase;
 D Snapshot(int limit,int context){
  if(Journal.test)testReadPhase="opening "+limit;
  if(!Tray.Verified(root))throw new IOException("Niezgodne sumy silnika.");
  string path=Path.Combine(Tray.EngineFolder(root),"observe5.py");
  using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","")!="D880E303E6DC93CA9742F3AE7930DFC7FFA116400CD1D7BCE23307B813F5D996")throw new IOException("Zmieniono plik odczytu.");
  string python=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B observe5.py "+limit+" "+context){CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=Tray.EngineFolder(root),RedirectStandardOutput=true})){
   if(Journal.test)testReadPhase="started "+limit;var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(30000)||p.ExitCode!=0)throw new IOException("Brak bieżących danych próby.");var result=new JavaScriptSerializer{MaxJsonLength=96000000}.Deserialize<D>(read.Result);if(Journal.test)testReadPhase="ready "+limit;return result;
  }
 }
 A HiddenRows=new A();
 string loadedRun="",pinRun="";
 int requested,held,contextLoaded;
 int Needed(){return Math.Max(Engine.RequiredHistory(rules),Engine.RequiredHistory(baseline));}
 A Read(int limit){
  contextLoaded=Needed();var data=Snapshot(limit,contextLoaded);HiddenRows=(A)data["hidden"];loadedRun=(string)data["run"];return (A)data["rows"];
 }
 void Pin(){
  if(window.SelectedIndex<0||window.SelectedIndex>=rows.Count)return;
  held=(int)((A)rows[rows.Count-1-window.SelectedIndex])[0];pinRun=loadedRun;
 }
 internal bool FirstView {get{return !busy&&headline.Text==Tray.FirstTrialHint&&rows.Count==0;}}
 void UpdateRows(){
  int ticket=++requested;
  if(busy)return;busy=true;
  try{
   if(Tray.BeforeFirstTrial()&&rows.Count==0){headline.Text=Tray.FirstTrialHint;FinishRows(ticket);return;}
   int n=int.Parse(Convert.ToString(range.SelectedItem,System.Globalization.CultureInfo.InvariantCulture),System.Globalization.CultureInfo.InvariantCulture),context=Needed();
   // Capture the control handle on its owning thread before starting the worker.
   var owner=Handle;
   Task.Run(()=>Snapshot(n,context)).ContinueWith(task=>{
    try{BeginInvoke(new Action(()=>{
     try{
      if(task.IsCanceled)throw new OperationCanceledException();
      if(task.IsFaulted)throw task.Exception.GetBaseException();
      var data=task.Result;
      if(InvokeRequired)throw new InvalidOperationException("Snapshot publication outside UI thread");
      if(Journal.test)testReadPhase="received "+n+" / UI="+System.Threading.Thread.CurrentThread.ManagedThreadId+" / ticket="+ticket;
   if((string)data["run"]!=Path.GetFileName(Tray.ReadRun()))throw new IOException("Próba zmieniła się podczas odczytu.");
   if(IsDisposed||ticket!=requested){if(Journal.test)testReadPhase+=" / discarded disposed="+IsDisposed+" requested="+requested;return;}
   contextLoaded=context;rows=(A)data["rows"];HiddenRows=(A)data["hidden"];loadedRun=(string)data["run"];
   updating=true;window.BeginUpdate();window.Items.Clear();
   int target=held==0&&rows.Count>0?0:-1;
   for(int j=rows.Count-1;j>=0;j--){
    A r=(A)rows[j];if(held==(int)r[0]&&pinRun==loadedRun)target=window.Items.Count;
    window.Items.Add("#"+r[0]+"   "+Local(r));
   }
   window.SelectedIndex=target;window.EndUpdate();updating=false;
   Play();headline.Text=rows.Count==0?"Brak pomiaru":target<0?"Przypięto #"+held+" poza zakresem lub próbą. Poszerz zakres albo wybierz Najnowsze.":held>0?"Przypięto #"+held:"Ostatnie okno "+window.Items[0];

     }catch(Exception e){RowsError(e);}
     finally{FinishRows(ticket);}
    }));}catch(InvalidOperationException){/* Control handle destroyed: no publication. */}
   },TaskScheduler.Default);
  }catch(Exception e){try{RowsError(e);}finally{FinishRows(ticket);}}
 }
 void RowsError(Exception e){
  if(Journal.test)testReadPhase+=" / error="+e.ToString();
  Journal.Log("Model","Odczyt",e.GetType().Name);headline.Text="Odczyt nieaktualny   /   "+e.Message;
 }
 void FinishRows(int ticket){
  updating=false;busy=false;if(!IsDisposed&&requested!=ticket)UpdateRows();
 }
 void Edit(int j){
  inputs.Items.Clear();int end=j<11?rules.Count:j;
  for(int i=0;i<end;i++)inputs.Items.Add(Engine.Key(i)+"   "+rules[i].Name,j>=11&&rules[j].Inputs.Contains(i));
  if(j<11){name.Text="";op.SelectedIndex=0;num.Value=1;id.Value=0;return;}
  Rule q=rules[j];name.Text=q.Name;op.SelectedIndex=q.Op;num.Value=q.N;id.Value=q.Event;if(q.Op==6)supp.SelectedIndex=supp.Items.IndexOf(q.FeedName);
 }
 void Refill(int k){
  updating=true;which.Items.Clear();which.Items.Add("+ Nowy węzeł");for(int i=11;i<rules.Count;i++)which.Items.Add(Engine.Key(i)+"  "+rules[i].Name);
  which.SelectedIndex=k>=11?k-10:0;updating=false;RefreshEditor(k);map.selected=k>=11?k:rules.Count-1;
 }
 void Commit(){
  int j=which.SelectedIndex==0?rules.Count:which.SelectedIndex+10;
  var a=inputs.CheckedIndices.Cast<int>().ToArray();
  var q=new Rule(name.Text.Trim(),op.SelectedIndex,(int)num.Value,op.SelectedIndex==6?new int[0]:a){Channel=a.Length==1?a[0]:-1,Event=(int)id.Value,FeedName=supp.SelectedItem as string};
  Journal.Log("Model","Przeliczenie projektu");var next=rules.ToList();if(j==rules.Count)next.Add(q);else next[j]=q;
  new Engine(next,new A());previousRules=rules;projectDirty=true;rules=next;Refill(j);Play();Page(2);
 }
 void ListVersions(){
  versions.Items.Clear();versions.Items.Add("Domyślny");foreach(string f in Directory.GetFiles(dir,"model-*.json").OrderByDescending(x=>x))versions.Items.Add(Path.GetFileNameWithoutExtension(f));versions.SelectedIndex=0;
 }
 List<Rule> LoadChoice(){
  var r=versions.SelectedIndex==0?Engine.Default():js.Deserialize<List<Rule>>(File.ReadAllText(Path.Combine(dir,versions.Text+".json")));
  new Engine(r,new A());return r;
 }
 void Editor(){
  var p=pages[3];which=Combo(230);op=Combo(212,Engine.Ops);name=new TextBox{Width=208,MaxLength=36,Margin=new Padding(4,8,4,4)};num=Num(0,65535,1);id=Num(0,65535,0);
  inputs=new CheckedListBox{Dock=DockStyle.Fill,CheckOnClick=true,BackColor=card,ForeColor=fg,BorderStyle=BorderStyle.None,IntegralHeight=false};
  p.Controls.Add(inputs);which.SelectedIndexChanged+=(s,e)=>{if(!updating&&!editing){
   if(LeaveEditor())RefreshEditor(which.SelectedIndex==0?-1:which.SelectedIndex+10);
   else{editing=true;which.SelectedIndex=editedIndex;editing=false;}
  }};
  supp=Combo(355,feeds.Select(x=>x.Name).ToArray());supp.DropDownWidth=620;versions=Combo(220);ListVersions();
  EventHandler mark=(s,e)=>{if(!editing&&!updating)ruleEdited=true;};
  name.TextChanged+=mark;op.SelectedIndexChanged+=mark;supp.SelectedIndexChanged+=mark;num.ValueChanged+=mark;id.ValueChanged+=mark;
  inputs.ItemCheck+=(s,e)=>{if(!editing&&!updating)ruleEdited=true;};
  var a=Bar(50);Add(a,which,"Nazwa",name,op,"N",num,Btn("Przelicz",Commit));
  var b=Bar(50);Add(b,"ID (0 = wszystkie)",id,"Dodatkowy kanał",supp,Btn("Usuń ostatni",()=>{if(rules.Count<=12||!LeaveEditor())return;previousRules=rules.ToList();projectDirty=true;rules.RemoveAt(rules.Count-1);Refill(-1);Play();}));
  var c=Bar(52);c.Dock=DockStyle.Bottom;
  Add(c,Btn("Zapisz wersję",()=>{if(ruleEdited)throw new IOException("Najpierw przelicz zmienioną regułę.");string key="model-"+DateTime.Now.ToString("yyyyMMdd-HHmmssfff");Save(key+".json",rules);ListVersions();versions.SelectedIndex=1;Save("selected.json",rules);projectDirty=false;}),versions,Btn("Wczytaj",()=>{if(!LeaveEditor())return;previousRules=rules;rules=LoadChoice();projectDirty=true;Refill(-1);Play();}),Btn("Ustaw jako bazę",()=>{baseline=LoadChoice();Play();Page(4);}),Btn("Porównaj",()=>Page(4)),Btn("Cofnij zmianę",()=>{if(previousRules==null||!LeaveEditor())return;rules=previousRules;previousRules=null;projectDirty=true;Refill(-1);Play();}));
  p.Controls.Add(c);p.Controls.Add(Line("Zaznacz wcześniejsze wejścia. Dla A → B kolejność wynika z listy. Próg ID wymaga jednego kanału K. Źródło dodatkowe korzysta z ostatniego świeżego odczytu. Ostatni węzeł jest wynikiem symulacji.",62,muted));p.Controls.Add(b);p.Controls.Add(a);Refill(-1);
 }
 public Studio(){
  Directory.CreateDirectory(dir);Font=new Font("Segoe UI",10);BackColor=bg;ForeColor=fg;Padding=new Padding(0);
  var host=new Panel{Dock=DockStyle.Fill};Controls.Add(host);var nav=Bar(48);
  foreach(string t in new[]{"01   Kanały 72 h","02   Adaptacja","03   Mapa modelu","04   Edytor reguł","05   Porównanie"}){
   int i=pages.Count;var tab=Btn(t,()=>Page(i));tabs.Add(tab);nav.Controls.Add(tab);var page=new Panel{Dock=DockStyle.Fill};pages.Add(page);host.Controls.Add(page);
  }
  footer=Line("Odczyty dodatkowe są oddzielone od prób modeli w czterech kanałach.",30,muted);footer.Dock=DockStyle.Bottom;Controls.Add(footer);
  var control=Bar(45);range=Combo(82,"15","60","120","360","1440","4320");range.SelectedIndex=2;window=Combo(210);range.Visible=false;Add(control,"Okno analizy",window,Btn("Najnowsze",()=>{held=0;if(window.Items.Count>0){updating=true;window.SelectedIndex=0;updating=false;SelectNode(map.selected);}headline.Text="Ostatni pomiar";}),Btn("Folder modeli",()=>Process.Start("explorer.exe","\""+dir+"\"")));
  Controls.Add(control);nav.Visible=false;headline=Line("Stan pomiaru",32,accent);headline.Dock=DockStyle.None;headline.Width=380;headline.Margin=new Padding(8,3,2,2);control.Controls.Add(headline);
  history=Grid("Okno|74","Czas lokalny|155","Stan|108","Źródło|98","Zdarzenia|96","ID / poziom × liczba lub przyczyna|660");pages[0].Controls.Add(history);
  channelSummary=Line("",42,accent);pages[0].Controls.Add(channelSummary);source=Combo(160,Engine.Names.Take(4).ToArray());var sources=Bar(48);sources.Controls.Add(source);
  foreach(string t in Engine.Names.Take(4)){string n=t;sources.Controls.Add(Btn(t,()=>source.SelectedItem=n));}pages[0].Controls.Add(sources);
  source.SelectedIndexChanged+=(s,e)=>ShowChannels();history.DoubleClick+=(s,e)=>Jump(history,source.SelectedIndex);
  Track("selected.json");Track("sources.json");InitFeeds();sampler.Stop();
  Graph();
  string config=Path.Combine(dir,"selected.json");if(File.Exists(config))try{var q=js.Deserialize<List<Rule>>(File.ReadAllText(config));new Engine(q,new A());rules=q;}catch{headline.Text="Nie udało się odczytać wersji.";}
  Editor();proof=Grid("Okno|78","Czas lokalny|146","Baza|133","Projekt|135","Ślad wyniku projektu|405","Wpis historyczny|204");pages[4].Controls.Add(proof);onlyChanges.Dock=DockStyle.Top;onlyChanges.CheckedChanged+=(s,e)=>Play();pages[4].Controls.Add(onlyChanges);score=Line("",43,accent);pages[4].Controls.Add(score);pages[4].Controls.Add(Line("Symulacja na zapisanych danych. Dwuklik pokazuje przyczyny. Zmiana modelu nie zmienia decyzji Windows ani wpisów historycznych.",40,muted));proof.ShowItemToolTips=true;proof.DoubleClick+=(s,e)=>Jump(proof,rules.Count-1);
  range.SelectedIndexChanged+=(s,e)=>UpdateRows();window.SelectedIndexChanged+=(s,e)=>{if(!updating){Pin();headline.Text="Przypięto #"+held;SelectNode(map.selected);if(coverage.Visible)RefreshCoverage();}};
  Page(2);
  Disposed+=(s,e)=>{sampler.Dispose();refresh.Dispose();};
 }
 void Jump(ListView l,int k){if(l.SelectedItems.Count==0)return;window.SelectedIndex=rows.Count-1-(int)l.SelectedItems[0].Tag;SelectNode(k);Page(2);}
}
