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
using D=System.Collections.Generic.Dictionary<string,object>;
using A=System.Collections.ArrayList;

partial class Trend:Panel {
 public A data=new A();
 public int metric;
 public Color ink;
 public string caption;
 public Action<int> jump;
 ToolTip tip=new ToolTip();
 int last=-1;
 public Trend(string title,int k,Color color){
  DoubleBuffered=true;Dock=DockStyle.Fill;Margin=new Padding(6);BackColor=Color.FromArgb(22,39,57);
  SetStyle(ControlStyles.Selectable,true);TabStop=true;AccessibleRole=AccessibleRole.Chart;AccessibleName=title;AccessibleDescription="Strzałki wybierają okno. Enter otwiera szczegóły.";
  caption=title;metric=k;ink=color;Cursor=Cursors.Hand;
 }
 protected override void Dispose(bool disposing){if(disposing)tip.Dispose();base.Dispose(disposing);}
 int Pick(int x){return Math.Max(0,Math.Min(data.Count-1,(int)Math.Round((x-18.0)*Math.Max(0,data.Count-1)/Math.Max(1,Width-36))));}
 protected override void OnMouseMove(MouseEventArgs e){
  if(data.Count==0)return;
  int i=Pick(e.X);if(i==last)return;last=i;Invalidate();
  A r=(A)data[i];tip.SetToolTip(this,"Okno "+r[0]+"   •   "+Clock(r)+"   •   "+(r[metric]??"brak pomiaru")+"   •   Kliknij, aby zbadać");
 }
 protected override bool IsInputKey(Keys k){return k==Keys.Left||k==Keys.Right||k==Keys.Home||k==Keys.End||k==Keys.Enter||base.IsInputKey(k);}
 protected override void OnKeyDown(KeyEventArgs e){
  if(data.Count==0)return;
  if(last<0||last>=data.Count)last=data.Count-1;
  switch(e.KeyCode){
   case Keys.Left:last=Math.Max(0,last-1);break;
   case Keys.Right:last=Math.Min(data.Count-1,last+1);break;
   case Keys.Home:last=0;break;
   case Keys.End:last=data.Count-1;break;
   case Keys.Enter:jump((int)((A)data[last])[0]);break;
   default:base.OnKeyDown(e);return;
  }
  e.SuppressKeyPress=true;Invalidate();
 }
 void Interval(int x,out int start,out int end){
  int point=Pick(x);
  start=Math.Min(point,Math.Max(0,(int)Math.Floor((x-18.5)*(data.Count-1)/Math.Max(1,Width-36))));
  end=Math.Max(point,Math.Min(data.Count-1,(int)Math.Ceiling((x-17.5)*(data.Count-1)/Math.Max(1,Width-36))));
 }
 protected override void OnMouseClick(MouseEventArgs e){
  if(data.Count==0)return;
  Focus();int pos=Pick(e.X);last=pos;
  if(data.Count<=Width-36){jump((int)((A)data[pos])[0]);return;}
  int start,end;Interval(e.X,out start,out end);
  var menu=new ContextMenuStrip();
  for(int j=start;j<=end;j++){var r=(A)data[j];int id=(int)r[0];menu.Items.Add("#"+id+"  ·  "+Clock(r)+"   "+r[metric],null,(sender,args)=>jump(id));}
  menu.Closed+=(sender,args)=>BeginInvoke((Action)(()=>menu.Dispose()));menu.Show(this,e.Location);
 }
 string Clock(A r){return DateTime.Parse((string)r[1]).ToLocalTime().ToString("dd.MM HH:mm");}
 protected override void OnPaint(PaintEventArgs e){
  base.OnPaint(e);var g=e.Graphics;g.SmoothingMode=System.Drawing.Drawing2D.SmoothingMode.AntiAlias;
  int n=data.Count,w=Width-36,h=Height-88;if(w<40||h<8)return;
  TextRenderer.DrawText(g,caption,Font,new Point(14,11),Skin.Ink);
  if(n==0)return;
  int max=metric==3?4:metric==4?2:Math.Max(1,data.Cast<A>().Max(r=>Convert.ToInt32(r[metric])));
  using(var pen=new Pen(ink,2))using(var grey=new Pen(Skin.Line))using(var dot=new SolidBrush(ink))using(var gap=new SolidBrush(Color.FromArgb(215,255,170,84))){
   for(int a=0;a<=2;a++)g.DrawLine(grey,18,53+h*a/2,18+w,53+h*a/2);
   PointF prev=PointF.Empty;DateTime t=DateTime.MinValue;
   for(int j=0;j<n;j++){
    var row=(A)data[j];DateTime cur=DateTime.Parse((string)row[1]);
    if(row[metric]==null){t=DateTime.MinValue;g.DrawLine(Pens.Orange,18+w*j/Math.Max(1,n-1),53+h,18+w*j/Math.Max(1,n-1),57+h);continue;}
    float x=18+w*j/(float)Math.Max(1,n-1),y=53+h-h*Convert.ToSingle(row[metric])/max;
    if((int)row[3]<4)g.FillRectangle(gap,x-1,57+h,Math.Max(2,w/n),3);
    if(j>0 && (cur-t).TotalSeconds>0&&(cur-t).TotalSeconds<=90&&(int)row[0]==(int)((A)data[j-1])[0]+1)g.DrawLine(pen,prev,new PointF(x,y));
    else if(j>0)g.DrawLine(Pens.Orange,x,50,x,53+h);
    if(n<100||j==n-1)g.FillEllipse(dot,x-2,y-2,4,4);
    prev=new PointF(x,y);t=cur;
   }
   if(Focused&&last>=0&&last<n){
    int x=18+w*last/Math.Max(1,n-1);
    using(var p=new Pen(Skin.Ink))g.DrawLine(p,x,53,x,53+h);
    ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(ClientRectangle,-2,-2));
   }
   TextRenderer.DrawText(g,(Focused&&last>=0&&last<n?"#"+((A)data[last])[0]+"   "+(((A)data[last])[metric]??"brak pomiaru"):"Ostatnio   "+(((A)data[n-1])[metric]??"brak pomiaru"))+"    /    Skala  0–"+max,Font,new Point(14,30),ink);
   TextRenderer.DrawText(g,Clock((A)data[0]),Font,new Point(14,Height-24),Skin.Muted);
   TextRenderer.DrawText(g,Clock((A)data[n-1]),Font,new Point(Width-110,Height-24),Skin.Muted);
  }
 }
}
partial class Tray {
 static Color card=Color.FromArgb(22,39,57),muted=Color.FromArgb(167,190,211),gold=Color.FromArgb(255,194,108);
 Panel main=new Panel{Dock=DockStyle.Fill};
 List<Panel> pages=new List<Panel>();List<Button> nav=new List<Button>();
 List<Trend> plots=new List<Trend>();
 Dictionary<string,ListView> tables=new Dictionary<string,ListView>();
 D snap=new D();
 Label count=new Label(),policy=new Label(),msg=new Label();
 TextBox inspect=Box(),advice=Box();
 CheckBox[] bits=new CheckBox[5];int version=0;bool busy=false;int current=0;
 ComboBox period=new Picker{DropDownStyle=ComboBoxStyle.DropDownList,Width=128};
 TextBox search=new TextBox{Width=190};
 static TextBox Box(){return new TextBox{ReadOnly=true,Multiline=true,ScrollBars=ScrollBars.Vertical,ForeColor=fg,BackColor=card,BorderStyle=BorderStyle.None,Dock=DockStyle.Fill,Font=new Font("Segoe UI",10)};}
 Label Line(string t,int height,Color c,float size=10){
  return new Label{Text=t,Height=height,ForeColor=c,Font=new Font("Segoe UI",size,FontStyle.Regular),Dock=DockStyle.Top,TextAlign=ContentAlignment.MiddleLeft,AutoEllipsis=true};
 }
 FlowLayoutPanel Tools(int h){return new FlowLayoutPanel{Height=h,Dock=DockStyle.Top,AutoScroll=true};}
 ListView Grid(string key,string cols){
  ListView v=key=="windows"?eventsList:new DetailTable();
  v.View=View.Details;v.BackColor=card;v.ForeColor=fg;v.FullRowSelect=true;v.Dock=DockStyle.Fill;v.HideSelection=false;v.MultiSelect=false;v.BorderStyle=BorderStyle.None;v.HeaderStyle=ColumnHeaderStyle.Nonclickable;
  foreach(string item in cols.Split('|')){var pair=item.Split('/');v.Columns.Add(pair[0],int.Parse(pair[1]));}
  tables[key]=v;
  return v;
 }
 void Rows(string name){
  if(!snap.ContainsKey(name))return;
  var g=tables[name];var old=g.SelectedItems.Count>0?g.SelectedItems[0]:null;
  g.BeginUpdate();g.Items.Clear();
  foreach(A a in (A)snap[name]){
   string[] r=a.Cast<object>().Select(x=>Convert.ToString(x)).ToArray();
   if(name=="trace"&&string.Join(" ",r).IndexOf(search.Text,StringComparison.OrdinalIgnoreCase)<0)continue;
   var item=new ListViewItem(r){Tag=a};
   if(r.Any(x=>x=="HOLD"||x=="denied"||x=="do oceny"||x=="luka"))item.ForeColor=gold;
   g.Items.Add(item);if(old!=null&&old.Text==item.Text&&(name!="patterns"||old.SubItems[1].Text==r[1]))item.Selected=true;
  }
  g.EndUpdate();
 }
 void OpenPage(int i){
  if(i<0||i>=pages.Count)return;
  if(current!=i)Keep();if(route!=null&&i!=2)CloseAnalysis();drawer.Visible=false;current=i;Journal.Log("Widok",nav[i].Text.Trim());for(int j=0;j<pages.Count;j++){pages[j].Visible=j==i;nav[j].BackColor=j==i?Color.FromArgb(25,70,83):card;nav[j].ForeColor=j==i?aqua:fg;}
  if(i>=8 && i<=12 && studio!=null){
   if(studio.Parent!=pages[i])pages[i].Controls.Add(studio);
   studio.Show();studio.Navigate(i-8);
  }
  section.Text=labels9[i];Text=ReleaseInfo.Title(labels9[i]);LayoutRail();
  if(i==13||i==16){if(care.Parent!=pages[i])pages[i].Controls.Add(care);if(!testing)care.Go(i==16?4:0);}
  if(i==14)DisplayAlerts();if(i==HunterPage){if(rangeOnLeave>=0){period.SelectedIndex=rangeOnLeave;rangeOnLeave=-1;}RenderHunter();}if(nav[i].Top<0||nav[i].Bottom>routes.Height)routes.ScrollControlIntoView(nav[i]);if(i==0)routes.AutoScrollPosition=Point.Empty;
  if(i==ArenaPage&&!testing)ArenaRefresh();pages[i].BringToFront();if(i==1&&!testing)RefreshEvents();if(i==5)ReadAdvice();
 }
 void FocusRow(int id){
  OpenPage(2);inspect.Visible=false;search.Clear();var grid=tables["trace"];
  foreach(ListViewItem it in grid.Items)if(it.Text==id.ToString()){it.Selected=true;it.EnsureVisible();grid.Focus();if(!testing&&!openingSignal)TraceSelection(id,false);return;}
  grid.SelectedItems.Clear();inspect.Visible=true;inspect.Text="Okno #"+id+" poza zakresem. Poszerz zakres historii.";
 }
 internal static string CausalAdvice(D report){
  object raw;D value;
  if(report==null||!report.TryGetValue("causal_r21",out raw)||(value=raw as D)==null)
   return "R21: HOLD — brak raportu przyczynowego.";
  object schema,authority,verdict;
  if(!value.TryGetValue("schema",out schema)||!Equals(schema,"moon-causal-advisory/1")||
     !value.TryGetValue("authority",out authority)||!Equals(authority,"advisory_only")||
     !value.TryGetValue("verdict",out verdict)||!(verdict is string))
   return "R21: HOLD — nieprawidłowy kontrakt raportu.";
  string v=(string)verdict;
  if(v!="LIVE"&&v!="NONLIVE"&&v!="HOLD")return "R21: HOLD — nieznany werdykt.";
  // Historical report only; not a fresh independent verification by UI.
  string meaning=v=="LIVE"?"potwierdzona mediacja w badanym torze":
    v=="NONLIVE"?"brak bieżącej mediacji w badanym kompletnym torze":"nierozstrzygnięte";
  return "R21 • zapisany wynik: "+v+" — "+meaning+
    "\r\nWynik doradczy; nie stanowi autoryzacji ani oceny bezpieczeństwa hosta.";
 }
 internal static string ObservationAdvice(D report,DateTimeOffset now){
  const string hold="R22 • EKSPERYMENTALNY — HOLD: brak zweryfikowanego źródła.";
  object raw;D v;
  if(report==null||!report.TryGetValue("observation_r22",out raw)||(v=raw as D)==null)return hold;
  object schema,authority,origin,stamp;
  if(!v.TryGetValue("schema",out schema)||!Equals(schema,"moon-observation-r22/1")||
     !v.TryGetValue("authority",out authority)||!Equals(authority,"advisory_only")||
     !v.TryGetValue("origin",out origin)||!Equals(origin,"experimental_unverified")||
     !v.TryGetValue("updated",out stamp)||!(stamp is string))return hold;
  DateTimeOffset t;
  if(!DateTimeOffset.TryParse((string)stamp,out t)||t>now||(now-t).TotalSeconds>120)return hold;
  int[] counts=new int[3];string[] keys={"bound","recovered","hold"};
  for(int i=0;i<3;i++){object n;if(!v.TryGetValue(keys[i],out n)||!(n is int)||(int)n<0||(int)n>4096)return hold;counts[i]=(int)n;}
  if(counts.Sum()>4096)return hold;
  return hold+"\r\nNiezaufana próbka eksperymentalna: BOUND "+counts[0]+" / RECOVERED "+counts[1]+" / HOLD "+counts[2];
 }
 internal static string ReconstructionAdvice(D report){
  const string hold="R27 • EKSPERYMENTALNY — HOLD: brak kwalifikowanego źródła rekonstrukcji.";
  object raw;D v;
  if(report==null||!report.TryGetValue("reconstruction_r27",out raw)||(v=raw as D)==null)return hold;
  object schema,authority,origin,status,receipt;
  if(!v.TryGetValue("schema",out schema)||!Equals(schema,"moon-reconstruction-r27/1")||
     !v.TryGetValue("authority",out authority)||!Equals(authority,"advisory_only")||
     !v.TryGetValue("origin",out origin)||!Equals(origin,"experimental_unverified")||
     !v.TryGetValue("status",out status)||!Equals(status,"RANKED_NOT_ATTRIBUTED")||
     !v.TryGetValue("frame_digest",out receipt)||!(receipt is string)||
     !System.Text.RegularExpressions.Regex.IsMatch((string)receipt,"^[a-f0-9]{64}$"))return hold;
  return hold+"\r\nZapisano ranking retrospektywny R27; kandydaci nie są potwierdzonym dowodem ani atrybucją AI.";
 }
 void ReadAdvice(){
  try{
   var d=new JavaScriptSerializer().Deserialize<D>(State());D ag=d.ContainsKey("agents")?d["agents"] as D:null;
   var b=new StringBuilder();b.AppendLine("Aktualizacja   "+DateTime.Parse((string)d["updated"]).ToLocalTime()+"   •   "+d["status"]);
   b.AppendLine().AppendLine(CausalAdvice(d));
   b.AppendLine(ObservationAdvice(d,DateTimeOffset.UtcNow));
   b.AppendLine(ReconstructionAdvice(d));
   b.AppendLine("BOUND: zgodność metamarkerów; RECOVERED: odzyskany dowód; HOLD: brak rozstrzygnięcia.");
   b.AppendLine("Wyniki R22 nie stanowią atrybucji AI ani upoważnienia do działania.");
   A issues=ag!=null&&ag.ContainsKey("issues")?ag["issues"] as A:null;
   if(issues==null)issues=new A();
   foreach(D issue in issues){
    b.AppendLine().AppendLine(issue["channel"]+"   /   "+issue["cause"]);
    if(issue.ContainsKey("restored"))b.AppendLine("Wznowione odczyty   "+issue["restored"]+" / 3");
    b.AppendLine("Zalecenie   "+issue["baseline"]);
    b.AppendLine("Wykonanie i skutek wymagają dowodu operatora.");
    if(issue.ContainsKey("origin"))b.AppendLine("Zestaw "+issue["origin"]+"   ·   prezentacje "+issue["presentations"]);
    foreach(var item in (D)issue["answers"]){var a=(D)item.Value;b.AppendLine(item.Key+"   •   "+a["status"]+"   "+(a.ContainsKey("code")?a["code"]:"kod nieustalony")+"   "+(a.ContainsKey("action")?a["action"]:""));}
    b.AppendLine("Weryfikacja   "+issue["verification"]);
   }
   if(issues.Count==0)b.AppendLine("Brak bieżących wskazań.");
   if(advice.Text!=b.ToString())advice.Text=b.ToString();
  }catch{advice.Text="Brak aktualnego raportu mitygacji.";}
 }
 D Query(string cmd,int rev,int mask,int limit,string expected=null){
  if(expected==null)expected=Path.GetFileName(ReadRun());
  if(string.IsNullOrEmpty(expected))throw new IOException("Brak pomiaru aktywnej próby.");
  if(!Verified(root))throw new Exception("Pliki aplikacji nie przeszły kontroli SHA-256.");
  string exe=Journal.Python();
  using(var p=Process.Start(new ProcessStartInfo(exe,"-I -S -B scope3.py "+cmd+" "+rev+" "+mask+" "+limit+" "+expected){UseShellExecute=false,WorkingDirectory=Tray.EngineFolder(root),CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true})){
   var read=p.StandardOutput.ReadToEndAsync();var err=p.StandardError.ReadToEndAsync();
   if(!p.WaitForExit(20000))throw new Exception("Nie potwierdzono operacji: timeout.");
   if(p.ExitCode!=0)throw new Exception("Nie potwierdzono operacji. Odśwież stan i sprawdź wersję zasad."+(testing?" [exit "+p.ExitCode+"] "+err.Result:""));
   var value=new JavaScriptSerializer{MaxJsonLength=48000000}.Deserialize<D>(read.Result);
   if((string)value["run"]!=expected)throw new IOException("Inna próba.");
   return value;
  }
 }
 int Mask(){int n=0;for(int i=0;i<5;i++)if(bits[i].Checked)n|=1<<i;return n;}
 void Draft(int mask){for(int i=0;i<5;i++)bits[i].Checked=(mask&(1<<i))!=0;}
 int viewRequest;bool pendingView,policyDraft;string currentRun="",draftRun="";int draftRev;
 async void UpdateData(string cmd){
  int ticket=cmd=="view"?++viewRequest:viewRequest;
  if(busy){if(cmd=="view")pendingView=true;else MessageBox.Show("Trwa odczyt. Spróbuj ponownie.");return;}
  if(cmd=="view"&&BeforeFirstTrial()&&snap.Count==0){
   count.Text="Brak pomiarów w tej instalacji";msg.Text=FirstTrialHint;return;
  }
  if(cmd=="undo"&&version<2){msg.Text="Brak poprzedniej wersji.";return;}
  if(cmd=="apply"||cmd=="undo"){
   if(currentRun!=Path.GetFileName(ReadRun())){msg.Text="Inna próba. Sprawdź aktywny zakres i odśwież.";return;}
   if(version<1)return;
   if(policyDraft&&(draftRun!=currentRun||draftRev!=version)){msg.Text="Szkic ma inną podstawę. Sprawdź symulację albo wczytaj bieżące zasady.";return;}
   if(MessageBox.Show((cmd=="undo"?"Przywrócić poprzedni zakres?":"Wdrożyć zaznaczone uprawnienia?")+" Zmiana dotyczy tylko nowych wpisów agentów w tej próbie.","MOON ŁOŚ",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
  }
  busy=true;var duration=Stopwatch.StartNew();
  try{
   string expectedRun=cmd=="view"?Path.GetFileName(ReadRun()):currentRun;
   if(string.IsNullOrEmpty(expectedRun)||expectedRun!=Path.GetFileName(ReadRun()))throw new IOException("Odśwież próbę przed zmianą.");
   int mask=Mask(),rev=version,limit=new int[]{15,60,120,360,1440,4320}[period.SelectedIndex];
   D result=await Task.Run(()=>Query(cmd,rev,mask,limit,expectedRun));
   if(IsDisposed||(cmd=="view"&&ticket!=viewRequest))return;
   if(expectedRun!=Path.GetFileName(ReadRun()))throw new IOException("Próba zmieniła się. Sprawdź potwierdzenie w jej historii.");
   bool changed=currentRun!=expectedRun;
   if(route!=null&&route.Run!=expectedRun){CloseAnalysis();Say("Zmiana próby. Szkic pozostał przy swojej sprawie.");}
   if(changed)tables["trace"].SelectedItems.Clear();
   currentRun=expectedRun;
   Journal.Log("Centrum",cmd,"OK",duration.ElapsedMilliseconds);snap=result;AccessStatus();
   if(changed||version!=(int)snap["rev"]){
    bool conflict=policyDraft&&cmd!="apply"&&cmd!="undo";
    version=(int)snap["rev"];
    if(!conflict){Draft((int)snap["mask"]);policyDraft=false;msg.Text="Odczytano aktywną wersję "+version+".";}
    else msg.Text="Inna rewizja zasad. Twój szkic zachowano. Porównaj i ponów symulację.";
   }
   if(cmd=="preview"){if(version==rev&&mask==Mask()){draftRun=currentRun;draftRev=version;}var r=(D)snap["sim"];msg.Text="Symulacja do 120 ostatnich okien   •   "+string.Join("    ",r.Select(x=>x.Key+"  "+x.Value))+"   •   bez zapisu";}
   policy.Text="Wersja "+version+"    /    Aktywny zakres "+snap["mask"]+"    /    Dozwolone wyłącznie wpisy w rejestrze tej próby";
   foreach(var chart in plots){chart.data=(A)snap["series"];chart.Invalidate();}
   var a=(A)snap["series"];count.Text=a.Count+" okien     •     "+a.Cast<A>().Sum(x=>(long)Convert.ToInt32(x[2]))+" zdarzeń     •     "+a.Cast<A>().Count(x=>(int)x[3]<4)+" z luką     •     "+a.Cast<A>().Count(x=>(int)x[4]==2)+" z dwiema ocenami zgodnymi z regułą";
   foreach(var k in tables.Keys)if(k!="windows"&&k!="alarms")Rows(k);
   ReadAdvice();
  }catch(Exception e){Journal.Log("Centrum",cmd,e.GetType().Name,duration.ElapsedMilliseconds);count.Text=msg.Text=e.Message;}
  finally{busy=false;if(pendingView&&!IsDisposed){pendingView=false;UpdateData("view");}}
 }
 void Build(){
  Text=ReleaseInfo.WindowTitle;Icon=new Icon(FileAt("Los.ico"),32,32);Font=new Font(Skin.Family,10.5f);AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;Size=new Size(1440,940);MinimumSize=new Size(580,510);StartPosition=FormStartPosition.CenterScreen;BackColor=bg;ForeColor=fg;
  surface=new Panel{Dock=DockStyle.Fill};Controls.Add(surface);
  var side=BuildNavigation();
  var body=new Panel{Dock=DockStyle.Fill,Padding=new Padding(18,8,18,8)};surface.Controls.Add(body);surface.Controls.Add(side);var workspace=new Panel{Dock=DockStyle.Fill};body.Controls.Add(workspace);workspace.Controls.Add(main);workspace.Controls.Add(drawer);
  var bar=Tools(48);period.Items.AddRange(new string[]{"15 okien","60 okien","120 okien","360 okien","1440 okien","4320 okien"});period.SelectedIndex=2;period.SelectedIndexChanged+=(s,e)=>{if(route!=null)CloseAnalysis();if(!testing){UpdateData("view");RefreshNotices();}};bar.Controls.Add(period);
  CommandBar(bar);
  access=Line("Security   /   Włącz odczyt na czas sesji przyciskiem Security (UAC).",29,gold);
  access.Dock=DockStyle.None;access.Width=412;bar.Controls.Add(access);period.Margin=new Padding(8,7,10,4);
  body.Controls.Add(bar);status=Line("Odczyt stanu…",31,aqua,11);body.Controls.Add(status);section=Line("Pulpit",46,fg,20);section.Font=new Font(Skin.Family,20,FontStyle.Bold);body.Controls.Add(section);
  live=Line("",26,aqua);live.Dock=DockStyle.Bottom;body.Controls.Add(live);
  var charts=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=3,RowCount=2};
  for(int j=0;j<3;j++)charts.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,33.33f));
  for(int j=0;j<2;j++)charts.RowStyles.Add(new RowStyle(SizeType.Percent,50));
  foreach(var chart in new[]{new Trend("Zdarzenia w odczytanych kanałach",2,aqua),new Trend("Pełne kanały  /  4",3,gold),new Trend("Zgodność z regułą  /  2",4,Color.LightSkyBlue),new Trend("Wolniejszy model  /  ms",5,Color.Plum),new Trend("Błędy i krytyczne",6,Color.LightSalmon),new Trend("Defender  /  ID 1116",7,Color.LightPink)}){chart.jump=FocusRow;charts.Controls.Add(chart,plots.Count%3,plots.Count/3);plots.Add(chart);}
  pages[0].Controls.Add(charts);InstallNotice();count=Line("Odczyt historii…",37,fg,12);pages[0].Controls.Add(count);
  var hint=Line("Pomarańczowy pasek oznacza lukę, pionowa linia przerwę ponad 90 s. Kliknij wykres, aby zbadać okno.",32,gold);hint.Dock=DockStyle.Bottom;pages[0].Controls.Add(hint);
  var ev=Tools(60);channels.DropDownStyle=ComboBoxStyle.DropDownList;channels.Items.AddRange(labels);channels.SelectedIndex=0;channels.SelectedIndexChanged+=(s,e)=>RefreshEvents();ev.Controls.Add(channels);
  ButtonFor(ev,"Pobierz 100",RefreshEvents);ButtonFor(ev,"Podgląd Windows",()=>Viewer(false));ButtonFor(ev,"Podgląd Windows (UAC)",()=>Viewer(true));ButtonFor(ev,"Zabezpieczenia Windows",()=>Open("windowsdefender:"));
  pages[1].Controls.Add(Grid("windows","Czas lokalny/168|ID/80|Dostawca/360|Poziom/80|Rekord/128"));eventsList.SelectedIndexChanged+=(s,e)=>Describe();
  details=Box();details.Dock=DockStyle.Bottom;details.Height=140;pages[1].Controls.Add(details);logInfo=Line("",38,aqua);pages[1].Controls.Add(logInfo);pages[1].Controls.Add(ev);
  var trace=Grid("trace","Okno/70|UTC/98|Reguła/138|Bielik/135|GPT-OSS/135|Próba obu/138|Security/115");
  pages[2].Controls.Add(trace);inspect.Dock=DockStyle.Bottom;inspect.Height=50;inspect.Visible=false;pages[2].Controls.Add(inspect);
  var f=Tools(46);f.AutoScroll=false;f.WrapContents=true;f.Controls.Add(search);ButtonFor(f,"Wyczyść filtr",()=>search.Clear());ButtonFor(f,"Luki",()=>search.Text="luka");ButtonFor(f,"Odmowy",()=>search.Text="denied");pages[2].Controls.Add(f);
  ButtonFor(f,"Obsłuż alert",()=>{if(trace.SelectedItems.Count==1)CaseFor(int.Parse(trace.SelectedItems[0].Text));});
  search.TextChanged+=(s,e)=>Rows("trace");trace.SelectedIndexChanged+=(s,e)=>{if(trace.SelectedItems.Count>0)inspect.Text=(string)((D)snap["details"])[trace.SelectedItems[0].Text];else inspect.Clear();};
  var ag=Grid("acts","Okno/60|Autor/88|Kontrola/90|Wniosek/92|Decyzja/85|Wersja/66|Zapis/88|Przyczyna/370");pages[3].Controls.Add(ag);
  ag.DoubleClick+=(s,e)=>{if(ag.SelectedItems.Count>0)FocusRow(int.Parse(ag.SelectedItems[0].Text));};
  var models=Grid("models","Model/115|Okna/76|Odpowiedzi/110|Reguła/90|Kontrola/120|Zgodne ID/108|Średnia ms/110|Pomiarów/95");models.Height=102;models.Dock=DockStyle.Top;pages[3].Controls.Add(models);
  pages[3].Controls.Add(Line("ALLOW zezwala tylko na wpis w rejestrze aplikacji. Dwuklik otwiera źródło oceny.",46,gold));
  pages[4].Controls.Add(Grid("patterns","Kanał/145|ID i poziom/145|Zdarzenia/140|Liczba okien/150|Ostatnie okno/155"));
  pages[4].Controls.Add(Line("Najczęstsze zdarzenia   /   do 200 grup według kanału, ID i poziomu",40,aqua));
  var inv=Grid("inv","Warunek/330|Potwierdzone/135|Niepotwierdzone/150|Wniosek/190");inv.Dock=DockStyle.Top;inv.Height=204;pages[4].Controls.Add(inv);
  pages[4].Controls.Add(Line("Stałość dotyczy wyłącznie badanych okien. Wcześniejsze wersje nie zapisywały identyfikatorów modeli.",48,gold));
  pages[5].Controls.Add(advice);pages[5].Controls.Add(Line("Zalecenia do weryfikacji   /   Modele nie wykonują poleceń w Windows",48,aqua,12));
  var stack=new FlowLayoutPanel{Dock=DockStyle.Fill,AutoScroll=true,WrapContents=false,FlowDirection=FlowDirection.TopDown};pages[6].Controls.Add(stack);
  policy=Line("",42,aqua);msg=Line("",46,gold);policy.Dock=msg.Dock=DockStyle.None;policy.Width=msg.Width=740;stack.Controls.Add(policy);
  int k=0;foreach(string text in new[]{"Bielik   /   zgłoszenie do oceny","Bielik   /   podsumowanie","GPT-OSS   /   zgłoszenie do oceny","GPT-OSS   /   podsumowanie","Zezwalaj na zgłoszenie luki przy zgodności obu modeli"}){
   var bit=new CheckBox{Text=text,Width=630,Height=34};bit.CheckedChanged+=(s,e)=>{if(!policyDraft){draftRun=currentRun;draftRev=version;}policyDraft=true;msg.Text="Projekt zmieniony. Przeprowadź symulację.";};bits[k++]=bit;stack.Controls.Add(bit);
  }
  var actions=Tools(96);actions.Dock=DockStyle.None;actions.Width=720;ButtonFor(actions,"Wstrzymaj wpisy w projekcie",()=>Draft(0));ButtonFor(actions,"Wczytaj bieżące",()=>{if(snap==null)return;if(policyDraft&&MessageBox.Show("Odrzucić szkic zasad i wczytać aktywną wersję?",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;Draft((int)snap["mask"]);policyDraft=false;msg.Text="Wczytano zasady "+version+".";});ButtonFor(actions,"Symuluj",()=>UpdateData("preview"));ButtonFor(actions,"Wdróż",()=>UpdateData("apply"));ButtonFor(actions,"Cofnij wdrożenie",()=>UpdateData("undo"));stack.Controls.Add(actions);stack.Controls.Add(msg);
  pages[7].Controls.Add(Grid("logs","Wersja/96|UTC/190|Operator/160|Operacja/156|Zakres/100"));pages[7].Controls.Add(Line("Suma uprawnień   •   Bielik 1 i 2   •   GPT-OSS 4 i 8   •   zgłaszanie luk 16   /   ostatnie 30 wersji",48,aqua));
  care=new Care();pages[13].Controls.Add(care);BuildAlerts();BuildHunter();BuildArena();
  studio=new Studio();
  studio.Dock=DockStyle.Fill;
  studio.OnPage=idx=>OpenPage(8+idx);
  studio.OnRow=FocusRow;
  pages[8].Controls.Add(studio);
  period.SelectedIndexChanged+=(s,e)=>studio.RangeIndex=period.SelectedIndex;
  ButtonFor(f,"Mapa okna",()=>{if(trace.SelectedItems.Count>0)studio.Locate(trace.SelectedItems[0].Text);else OpenPage(10);});
  ButtonFor(f,"Kanały",()=>OpenPage(8));
  ButtonFor(f,"Mitygacje",Advice);
  f.ClientSizeChanged+=(s,e)=>{if(f.Width>150)f.Height=Math.Max(46,f.GetPreferredSize(new Size(f.Width,0)).Height);};
  BindInspector();OpenPage(0);
 }
}
