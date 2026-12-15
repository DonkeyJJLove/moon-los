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
 A rows=new A();bool updating,busy;Timer refresh=new Timer{Interval=15000};
 static Label Line(string t,int h,Color c){return new Label{Text=t,Dock=DockStyle.Top,Height=h,ForeColor=c,TextAlign=ContentAlignment.MiddleLeft,AutoEllipsis=true};}
 static FlowLayoutPanel Bar(int h){return new FlowLayoutPanel{Height=h,Dock=DockStyle.Top,AutoScroll=true,BackColor=bg};}
 static ComboBox Combo(int w,params string[] items){var c=new ComboBox{Width=w,DropDownStyle=ComboBoxStyle.DropDownList,DropDownWidth=Math.Max(270,w),Margin=new Padding(5,7,5,4)};c.Items.AddRange(items);if(items.Length>0)c.SelectedIndex=0;return c;}
 static CheckBox Toggle(string t){return new CheckBox{Text=t,AutoSize=true,Margin=new Padding(6,10,6,4)};}
 static NumericUpDown Num(int a,int b,int x){return new NumericUpDown{Minimum=a,Maximum=b,Value=x,Width=75,Margin=new Padding(4,7,4,4)};}
 static Button Btn(string t,Action act){var b=new Button{Text=t,AutoSize=true,Height=33,FlatStyle=FlatStyle.Flat,ForeColor=fg,BackColor=card,Cursor=Cursors.Hand,Padding=new Padding(5,2,5,2)};b.FlatAppearance.BorderColor=Color.FromArgb(49,83,104);b.Click+=(s,e)=>{try{act();}catch(Exception ex){MessageBox.Show(ex.Message);}};return b;}
 static void Add(Control p,params object[] list){foreach(var o in list)p.Controls.Add(o as Control??new Label{Text=o.ToString(),AutoSize=true,Margin=new Padding(4,10,3,3),ForeColor=muted});}
 static ListView Grid(params string[] cols){var l=new ListView{View=View.Details,Dock=DockStyle.Fill,FullRowSelect=true,MultiSelect=false,HideSelection=false,ForeColor=fg,BackColor=card,BorderStyle=BorderStyle.None};foreach(var c in cols){var f=c.Split('|');l.Columns.Add(f[0],int.Parse(f[1]));}return l;}
 void Save(string file,object data){
  string dest=Path.Combine(dir,file),tmp=dest+".tmp";File.WriteAllText(tmp,js.Serialize(data));if(File.Exists(dest))File.Replace(tmp,dest,null);else File.Move(tmp,dest);Journal.Log("Konfiguracja",file=="sources.json"?"Źródła":"Zapis modelu");
 }
 void Page(int i){if(OnPage!=null){OnPage(i);return;}Navigate(i);}
 public void Navigate(int i){if(i!=2&&coverage!=null)coverage.Hide();if(i!=2&&webView!=null)webView.Hide();for(int j=0;j<pages.Count;j++){pages[j].Visible=i==j;tabs[j].ForeColor=j==i?accent:fg;tabs[j].BackColor=j==i?Color.FromArgb(29,70,83):card;}pages[i].BringToFront();}
 void ShowChannels(){
  if(rows.Count==0)return;
  int k=source.SelectedIndex,good=0,total=0;
  history.BeginUpdate();history.Items.Clear();
  for(int j=rows.Count-1;j>=0;j--){
   A r=(A)rows[j];A c=(A)((A)r[2])[k];if((string)c[0]=="OK")good++;total+=(int)(c[1]??0);
   var it=new ListViewItem(new[]{r[0].ToString(),Local(r),c[0].ToString(),c[3].ToString(),(c[1]??"—").ToString(),c[4]+" "+string.Join("    ",((D)c[2]).Select(x=>x.Key+" × "+x.Value))});it.Tag=j;if((string)c[0]!="OK")it.ForeColor=gold;history.Items.Add(it);
  }
  history.EndUpdate();channelSummary.Text=source.Text+"    /    "+good+" z "+rows.Count+" pełnych odczytów    /    "+total+" zliczonych zdarzeń    /    dwuklik otwiera okno w grafie";
 }
 string Local(A r){return DateTime.Parse((string)r[1]).ToLocalTime().ToString("dd.MM HH:mm:ss");}
 void SelectNode(int k){
  if(engine==null||rows.Count==0)return;
  int i=Math.Max(0,rows.Count-1-Math.Max(0,window.SelectedIndex));map.index=i;map.selected=k;map.Invalidate();
  int yes=engine.val.Count(v=>v[k]==1),no=engine.val.Count(v=>v[k]==0);
  var outputs=rules.Select((q,j)=>q.Inputs.Contains(k)?Engine.Key(j)+" "+q.Name:null).Where(x=>x!=null);
  report.Text=Engine.Key(k)+"   "+rules[k].Name+"    /    "+Engine.States[engine.val[i][k]+1]+"    •    spełniony "+yes+"    •    niespełniony "+no+"    •    brak danych "+(rows.Count-yes-no)+"\r\n"+engine.why[i][k]+"\r\nWyjścia   "+string.Join("   /   ",outputs);
 }
 void Play(){
  engine=new Engine(rules,rows);var orig=new Engine(baseline,rows);
  map.model=engine;map.Arrange();int diff=0,yes=0,no=0;
  proof.BeginUpdate();proof.Items.Clear();
  for(int j=rows.Count-1;j>=0;j--){
   var r=(A)rows[j];int a=orig.val[j].Last(),b=engine.val[j].Last();if(a!=b)diff++;if(b==1)yes++;if(b==0)no++;
   var item=new ListViewItem(new[]{r[0].ToString(),Local(r),Engine.States[a+1],Engine.States[b+1],TraceResult(engine,j),r[7]+" / "+r[8]});item.ToolTipText="Baza: "+TraceResult(orig,j)+"  /  Projekt: "+item.SubItems[4].Text;item.Tag=j;if(a!=b)item.ForeColor=accent;else if(b<0)item.ForeColor=gold;proof.Items.Add(item);
  }
  proof.EndUpdate();score.Text="Wynik ostatniego węzła   •   "+rules.Last().Name+"    /    TAK "+yes+"    NIE "+no+"    BRAK "+(rows.Count-yes-no)+"    /    zmiany względem bazy "+diff;
  SelectNode(Math.Min(map.selected,rules.Count-1));ShowChannels();if(coverage!=null&&coverage.Visible)RefreshCoverage();
 }
 A Read(int limit){
  string path=Path.Combine(root,"engine15","observe5.py");
  using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(path))).Replace("-","")!="C9F51064E28FB2E63FC5DF50B587033223213EA9B13EB59B411CCB24A5CA59F6")throw new IOException("Zmieniono plik odczytu.");
  string python=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B observe5.py "+limit){CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=Path.Combine(root,"engine15"),RedirectStandardOutput=true})){
   var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(30000)||p.ExitCode!=0)throw new IOException("Brak bieżących danych próby.");return (A)new JavaScriptSerializer{MaxJsonLength=96000000}.Deserialize<D>("{\"rows\":"+read.Result+"}")["rows"];
  }
 }
 async void UpdateRows(){
  if(busy)return;busy=true;
  try{
   int n=int.Parse(range.Text);var data=await Task.Run(()=>Read(n));if(IsDisposed||data.Count==0)return;
   string prior=window.SelectedIndex>0?window.Text:null;rows=data;updating=true;window.BeginUpdate();window.Items.Clear();
   for(int j=rows.Count-1;j>=0;j--){A r=(A)rows[j];window.Items.Add("#"+r[0]+"   "+Local(r));}
   window.SelectedIndex=prior==null?0:Math.Max(0,window.Items.IndexOf(prior));window.EndUpdate();updating=false;
   Play();headline.Text="MOON  ŁOŚ     /     Analiza kanałów     •     ostatnie okno "+window.Items[0];
  }catch(Exception e){Journal.Log("Model","Odczyt",e.GetType().Name);headline.Text="Odczyt nieaktualny   /   "+e.Message;}finally{updating=false;busy=false;}
 }
 void Edit(int j){
  inputs.Items.Clear();int end=j<11?rules.Count:j;
  for(int i=0;i<end;i++)inputs.Items.Add(Engine.Key(i)+"   "+rules[i].Name,j>=11&&rules[j].Inputs.Contains(i));
  if(j<11){name.Text="";op.SelectedIndex=0;num.Value=1;id.Value=0;return;}
  Rule q=rules[j];name.Text=q.Name;op.SelectedIndex=q.Op;num.Value=q.N;id.Value=q.Event;if(q.Op==6)supp.SelectedIndex=supp.Items.IndexOf(q.FeedName);
 }
 void Refill(int k){
  updating=true;which.Items.Clear();which.Items.Add("+ Nowy węzeł");for(int i=11;i<rules.Count;i++)which.Items.Add(Engine.Key(i)+"  "+rules[i].Name);
  which.SelectedIndex=k>=11?k-10:0;updating=false;Edit(k);map.selected=k>=11?k:rules.Count-1;
 }
 void Commit(){
  int j=which.SelectedIndex==0?rules.Count:which.SelectedIndex+10;
  var a=inputs.CheckedIndices.Cast<int>().ToArray();
  var q=new Rule(name.Text.Trim(),op.SelectedIndex,(int)num.Value,op.SelectedIndex==6?new int[0]:a){Channel=a.Length==1?a[0]:-1,Event=(int)id.Value,FeedName=supp.SelectedItem as string};
  Journal.Log("Model","Przeliczenie projektu");var next=rules.ToList();if(j==rules.Count)next.Add(q);else next[j]=q;
  new Engine(next,new A());rules=next;Refill(j);Play();Page(2);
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
  p.Controls.Add(inputs);which.SelectedIndexChanged+=(s,e)=>{if(!updating)Edit(which.SelectedIndex==0?-1:which.SelectedIndex+10);};
  supp=Combo(355,feeds.Select(x=>x.Name).ToArray());supp.DropDownWidth=620;versions=Combo(220);ListVersions();
  var a=Bar(50);Add(a,which,"Nazwa",name,op,"N",num,Btn("Przelicz",Commit));
  var b=Bar(50);Add(b,"ID (0 = wszystkie)",id,"Dodatkowy kanał",supp,Btn("Usuń ostatni",()=>{if(rules.Count<=12)return;rules.RemoveAt(rules.Count-1);Refill(-1);Play();}));
  var c=Bar(52);c.Dock=DockStyle.Bottom;
  Add(c,Btn("Zapisz wersję",()=>{string key="model-"+DateTime.Now.ToString("yyyyMMdd-HHmmssfff");Save(key+".json",rules);ListVersions();versions.SelectedIndex=1;Save("selected.json",rules);}),versions,Btn("Wczytaj",()=>{rules=LoadChoice();Refill(-1);Play();}),Btn("Ustaw jako bazę",()=>{baseline=LoadChoice();Play();Page(4);}),Btn("Porównaj",()=>Page(4)));
  p.Controls.Add(c);p.Controls.Add(Line("Zaznacz wcześniejsze wejścia. Dla A → B kolejność wynika z listy. Próg ID wymaga jednego kanału K. Źródło dodatkowe korzysta z ostatniego świeżego odczytu. Ostatni węzeł jest wynikiem symulacji.",62,muted));p.Controls.Add(b);p.Controls.Add(a);Refill(-1);
 }
 public Studio(){
  Directory.CreateDirectory(dir);Font=new Font("Segoe UI",10);BackColor=bg;ForeColor=fg;Padding=new Padding(0);
  var host=new Panel{Dock=DockStyle.Fill};Controls.Add(host);var nav=Bar(48);
  foreach(string t in new[]{"01   Kanały 72 h","02   Adaptacja","03   Mapa modelu","04   Edytor reguł","05   Porównanie"}){
   int i=pages.Count;var tab=Btn(t,()=>Page(i));tabs.Add(tab);nav.Controls.Add(tab);var page=new Panel{Dock=DockStyle.Fill};pages.Add(page);host.Controls.Add(page);
  }
  footer=Line("Odczyty dodatkowe są oddzielone od prób modeli w czterech kanałach.",30,muted);footer.Dock=DockStyle.Bottom;Controls.Add(footer);
  var control=Bar(45);range=Combo(82,"15","60","120","360","1440","4320");range.SelectedIndex=2;window=Combo(210);range.Visible=false;Add(control,"Okno analizy",window,Btn("Najnowsze",()=>{if(window.Items.Count>0)window.SelectedIndex=0;}),Btn("Folder modeli",()=>Process.Start("explorer.exe","\""+dir+"\"")));
  Controls.Add(control);nav.Visible=false;headline=Line("MOON  ŁOŚ    /    Analiza kanałów",50,accent);headline.Font=new Font("Segoe UI",16,FontStyle.Bold);headline.Height=26;headline.Font=Font;Controls.Add(headline);
  history=Grid("Okno|74","Czas lokalny|155","Stan|108","Źródło|98","Zdarzenia|96","ID / poziom × liczba lub przyczyna|660");pages[0].Controls.Add(history);
  channelSummary=Line("",42,accent);pages[0].Controls.Add(channelSummary);source=Combo(160,Engine.Names.Take(4).ToArray());var sources=Bar(48);sources.Controls.Add(source);
  foreach(string t in Engine.Names.Take(4)){string n=t;sources.Controls.Add(Btn(t,()=>source.SelectedItem=n));}pages[0].Controls.Add(sources);
  source.SelectedIndexChanged+=(s,e)=>ShowChannels();history.DoubleClick+=(s,e)=>Jump(history,source.SelectedIndex);
  InitFeeds();sampler.Stop();
  pages[2].Controls.Add(map);report=new TextBox{Dock=DockStyle.Bottom,Height=112,ReadOnly=true,Multiline=true,BackColor=card,ForeColor=fg,ScrollBars=ScrollBars.Vertical};pages[2].Controls.Add(report);map.pick=SelectNode;
  var m=Bar(46);Add(m,Btn("Oceny okna",()=>{if(window.SelectedIndex>=0)OnRow((int)((A)rows[rows.Count-1-window.SelectedIndex])[0]);}),Btn("Edytuj węzeł",()=>{Refill(map.selected);Page(3);}),Btn("Nowa relacja",()=>{Refill(-1);Page(3);}),Btn("Źródło",()=>{if(map.selected<4){source.SelectedIndex=map.selected;Page(0);}else Page(1);}),Btn("Pokrycie i plan",()=>{coverage.Show();coverage.BringToFront();RefreshCoverage();}),Btn("WWW",()=>{webView.Show();webView.BringToFront();RefreshWeb();}));pages[2].Controls.Add(m);InitCoverage();InitWeb();
  string config=Path.Combine(dir,"selected.json");if(File.Exists(config))try{var q=js.Deserialize<List<Rule>>(File.ReadAllText(config));new Engine(q,new A());rules=q;}catch{headline.Text="Nie udało się odczytać wersji.";}
  Editor();proof=Grid("Okno|78","Czas lokalny|146","Baza|133","Projekt|135","Ślad wyniku projektu|405","Wpis historyczny|204");pages[4].Controls.Add(proof);score=Line("",43,accent);pages[4].Controls.Add(score);pages[4].Controls.Add(Line("Symulacja na zapisanych danych. Dwuklik pokazuje przyczyny. Zmiana modelu nie zmienia decyzji Windows ani wpisów historycznych.",40,muted));proof.ShowItemToolTips=true;proof.DoubleClick+=(s,e)=>Jump(proof,rules.Count-1);
  range.SelectedIndexChanged+=(s,e)=>UpdateRows();window.SelectedIndexChanged+=(s,e)=>{if(!updating){SelectNode(map.selected);if(coverage.Visible)RefreshCoverage();}};
  Page(2);
  Disposed+=(s,e)=>{sampler.Dispose();refresh.Dispose();};
 }
 void Jump(ListView l,int k){if(l.SelectedItems.Count==0)return;window.SelectedIndex=rows.Count-1-(int)l.SelectedItems[0].Tag;SelectNode(k);Page(2);}
}
