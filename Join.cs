using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Diagnostics;
using System.Collections.Generic;
using System.Windows.Forms;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;
partial class Studio {
 public Action<int> OnPage,OnRow;
 public int RangeIndex { set{range.SelectedIndex=value;} }
 public void Locate(string id){
  int number;if(!int.TryParse(id,out number)||number<1)return;
  string active=Path.GetFileName(Tray.ReadRun());
  if(String.IsNullOrEmpty(active)||loadedRun.Length>0&&active!=loadedRun){Page(2);window.SelectedIndex=-1;headline.Text="Próba zmieniona. Odśwież i ponownie wybierz okno.";return;}
  Page(2);held=number;pinRun=loadedRun.Length==0?Path.GetFileName(Tray.ReadRun()):loadedRun;
  for(int j=0;j<rows.Count;j++)if((int)((A)rows[j])[0]==number){window.SelectedIndex=rows.Count-1-j;Pin();SelectNode(map.selected);return;}
  window.SelectedIndex=-1;headline.Text="Szukam okna #"+number;UpdateRows();
 }
 public void Reload(){UpdateRows();}
 public void SecurityPage(){source.SelectedIndex=3;UpdateRows();}
 public bool IsReady{get{return rows.Count>0&&map.model!=null&&proof.Items.Count>0&&history.Items.Count>0&&liveList.Items.Count>0;}}
 bool paused=true;
 public void PauseFeeds(){paused=true;sampler.Stop();footer.Text="Odczyty dodatkowe wstrzymane.";}
 public void ResumeFeeds(){if(!paused)return;paused=false;sampler.Start();TickFeed();}
 public void BeginLive(){UpdateRows();refresh.Tick+=(s,e)=>UpdateRows();refresh.Start();}
 public void Finish(){
  paused=true;sampler.Stop();refresh.Stop();Dispose();
 }
 public void TestIntegrated(){
  rows=Read(120);if(rows.Count==0)throw new Exception("Brak historii");
  updating=true;for(int j=rows.Count-1;j>=0;j--)window.Items.Add("#"+((A)rows[j])[0]+"   "+Local((A)rows[j]));window.SelectedIndex=0;updating=false;
  var realRows=rows;
  try{
   rows=new A();
   for(int i=0;i<4;i++){
    var cells=new A();for(int k=0;k<4;k++)cells.Add(new A{k==3&&i==0?"brak":"OK",0,new D(),"",""});
    rows.Add(new A{41+i,"2026-01-01T10:0"+i+":00Z",cells,new A{new A{0,1,1,0,"a"},new A{0,1,1,0,"b"}},1,1,1,"","","","","",1,0,new D()});
   }
   var g=new Engine(Engine.Default(),rows);
   var nested=Engine.Default();nested.Add(new Rule("Dalszy krok",2,3,15));
   if(Engine.RequiredHistory(nested)!=4)throw new Exception("Nested history");
   var suffix=new Engine(Engine.Default(),new A(rows.GetRange(3,1)),new A(rows.GetRange(1,2)));
   if(suffix.val.Count!=1||!g.val[3].SequenceEqual(suffix.val[0]))throw new Exception("Prefix");
   if(!TraceResult(g,2).Contains("R7 → R5 → R1 → K4 Security #41")||g.val[3].Last()!=1)throw new Exception("Ślad ciągłości");
   ((A)rows[3])[1]=((A)rows[2])[1];
   if(new Engine(Engine.Default(),rows).val[3].Last()!=-1)throw new Exception("Powtórzony czas");
  }finally{rows=realRows;}
  Play();CoveragePlan.Check();Page(2);coverage.Show();coverage.BringToFront();RefreshCoverage();
  if(coverageList.Items.Count<4||coverageSummary.Text.Length<30)throw new Exception("Coverage view");
  if(!coverageList.Items.Cast<ListViewItem>().Any(item=>((CoverageRow)item.Tag).Key=="goal-actor"))throw new Exception("Missing attribution gap");
  coverage.Hide();if(!IsReady)throw new Exception("Widoki modelu");
  Locate(((A)rows[0])[0].ToString());if(map.index!=0)throw new Exception("Wybór okna");
  window.SelectedIndex=0;
  headline.Text="Śledź najnowsze   ·   #"+((A)rows[rows.Count-1])[0];
  if(feeds.Count>1){
   var f=feeds[0];RestoreDraft(f);int target=f.Normal==300?299:f.Normal+1;
   slow.Value=target;CaptureDraft();RestoreDraft(feeds[1]);CaptureDraft();RestoreDraft(f);
   if(slow.Value!=target||f.Normal==target)throw new Exception("Źródło • szkic");
   feedDrafts.Clear();RestoreDraft(f);
  }
  for(int j=0;j<5;j++){Page(j);if(!pages[j].Visible)throw new Exception("Panel "+j);}
 }
}
partial class Tray {
 void SelfTest(){
  Opacity=0;ShowInTaskbar=false;Show();PerformLayout();
  var data=Query("view",0,0,120);if(((A)data["trace"]).Count==0)throw new Exception("Historia");
  for(int j=0;j<labels9.Length;j++){OpenPage(j);PerformLayout();if(!pages[j].Visible||pages[j].ClientSize.Width<500||pages[j].ClientSize.Height<185)throw new Exception("Widok "+j);}
  if(Fresh(126,125,true)||Fresh(125,126,true)||!Fresh(125,124,true)||Fresh(124,125,false)||AllowAutomaticStart()&&File.Exists(FileAt("STOP")))throw new Exception("Freshness / stop");
  string monitorArgs=" -I -S -B monitor3.py --continuous";
  string legacyArgs=" -I -S -B monitor3.py --hours 72";
  if(!MonitorArguments("py"+monitorArgs,"py")||!MonitorArguments("\"py\""+monitorArgs+" --resume","py")||
     !MonitorArguments("py"+legacyArgs,"py")||MonitorArguments("py"+monitorArgs+" --smoke","py")||
     MonitorArguments("other"+monitorArgs,"py"))throw new Exception("Monitor identity");
  PublicationTrack.Check();Journal.CheckPublication();
  studio.TestIntegrated();care.Verify();
  foreach(string topic in labels9)care.HelpFor(topic);
  if(Environment.GetEnvironmentVariable("MOON_CHECK_LOCAL_SERVICES")=="1"){
   foreach(var b in arenaLinks.Values)b.Parent.Show();
   CheckArena();WebObservation.Check();
  }
  if(File.ReadAllText(FileAt(@"runs\last.txt")).Trim()=="20000101T000000000000Z"){
   var h=ReadBatch(15,true);if(h.points.Count!=15||!h.points.All(p=>p.hypothesis!=null&&p.hypothesis.Contains("Bez prognozy")))throw new Exception("Shadow missing");
   studio.TrySettings();studio.CheckRangeUpdates();Trend.CheckDenseChart();
  }
  CheckInspector(data);CheckWindowAnalysis(data);CheckTablePainting();Proofs(data);BenchmarkHunter();BenchmarkAnalysis();CheckHunter(ReadBatch(120));CheckCases();OpenPage(0);
  if(Application.OpenForms.Count!=1 || nav.Count!=labels9.Length || pages.Count(x=>x.Visible)!=1)throw new Exception("Powielony interfejs");
  foreach(var n in new[]{13,14,ArenaPage,16,HunterPage,10,0}){OpenPage(n);PerformLayout();if(Application.OpenForms.Count!=1||current!=n||!pages[n].Visible)throw new Exception("Nawigacja");}
  if(plots.Any(x=>x.Width<100||x.Height<90))throw new Exception("Wykresy");
  Hide();
 }
}
partial class Tray {
 // Exercise the common control on the test form. Never launch the WWW service.
 [System.Runtime.InteropServices.DllImport("user32.dll")]
 static extern IntPtr SendMessage(IntPtr window,int message,IntPtr wparam,IntPtr lparam);
 static void CheckPartialRepaint(ListView list,ListViewItem item){
  var bounds=list.GetItemRect(item.Index);
  var cell=item.SubItems[1].Bounds;
  if(cell.Width<50||cell.Height<8)throw new Exception("Test cell not laid out");
  using(var image=new Bitmap(list.Width,list.Height)){
   list.DrawToBitmap(image,list.ClientRectangle);
   int left=cell.Left+4,top=cell.Top+2;
   var area=new Rectangle(left,top,Math.Min(150,cell.Width-8),cell.Height-4);
   int ink=0;
   int bg=image.GetPixel(left,top).ToArgb();
   for(int y=area.Top;y<area.Bottom;y++)for(int x=area.Left;x<area.Right;x++)
    if(image.GetPixel(x,y).ToArgb()!=bg)ink++;
   if(ink<20){
    if(Environment.GetEnvironmentVariable("MOON_CHECK_VIEWS")=="1"&&File.ReadAllText(FileAt(@"runs\last.txt")).Trim()=="20000101T000000000000Z")
     image.Save(FileAt("paint-failure.png"),System.Drawing.Imaging.ImageFormat.Png);
    throw new Exception("Missing second column text. Bounds "+cell+" selected="+item.Selected+" dark="+Skin.Dark+" contrast="+Skin.Contrast+" foreground="+item.ForeColor+" bg="+Color.FromArgb(bg)+" pixels="+ink);
   }
   // Windows can notify DrawItem without following up with DrawSubItem on hover.
   using(var before=image.Clone(area,image.PixelFormat)){
    using(var g=Graphics.FromImage(image)){
     var args=new DrawListViewItemEventArgs(g,item,bounds,item.Index,item.Selected?ListViewItemStates.Selected:0);
     typeof(ListView).GetMethod("OnDrawItem",System.Reflection.BindingFlags.Instance|System.Reflection.BindingFlags.NonPublic)
      .Invoke(list,new object[]{args});
    }
    for(int y=0;y<area.Height;y++)for(int x=0;x<area.Width;x++)
     if(before.GetPixel(x,y)!=image.GetPixel(left+x,top+y))throw new Exception("Partial hover erased a cell");
   }
  }
 }
 void CheckTablePainting(){
  OpenPage(ArenaPage);
  var list=arenaLists[0];list.Items.Clear();object token="Syntetyczny wiersz";
  var row=list.Items.Add(new ListViewItem(new[]{"Okno 42","Łódź  •  wynik × 5  →  ąść"}){Tag=token});
  try{
   foreach(string theme in new[]{"Ciemny","Jasny","Kontrastowy"}){
    Theme(theme);arenaTabs.SelectedIndex=0;PerformLayout();Refresh();
    foreach(bool selected in new[]{false,true}){
     row.Selected=selected;list.Refresh();
     var r=list.GetItemRect(row.Index);
     foreach(int x in new[]{12,322,25,410})SendMessage(list.Handle,0x0200,IntPtr.Zero,new IntPtr(((r.Top+8)<<16)|x));
     list.Update();
     if(row.Tag!=token||row.Selected!=selected)throw new Exception("Hover changed row state");
     CheckPartialRepaint(list,row);
    }
    CheckHeader(list,540);
    int first=list.Columns[0].Width;
    list.Columns[0].Width=first-45;CheckHeader(list,540);
    list.Columns[0].Width=first;CheckHeader(list,540);
    for(int n=0;n<75;n++)list.Items.Add(new ListViewItem(new[]{n.ToString(),"Wynik"}));
    list.EnsureVisible(list.Items.Count-1);list.Refresh();CheckHeader(list,540);
    while(list.Items.Count>1)list.Items.RemoveAt(list.Items.Count-1);
    list.Refresh();CheckHeader(list,540);CheckPartialRepaint(list,row);
    for(int n=0;n<75;n++)list.Items.Add(new ListViewItem(new[]{n.ToString(),"Wynik"}));
    list.EnsureVisible(list.Items.Count-1);
    // Same refresh sequence used by ArenaRender and the channel history.
    list.BeginUpdate();
    try{list.Items.Clear();list.Items.Add(row);}finally{list.EndUpdate();}
    list.Refresh();CheckHeader(list,540);CheckPartialRepaint(list,row);
    for(int i=0;i<arenaTabs.TabCount;i++){
     arenaTabs.SelectedIndex=i;
     var rect=arenaTabs.GetTabRect(i);
     int need=TextRenderer.MeasureText(arenaNames[i],arenaTabs.Font,Size.Empty,TextFormatFlags.NoPadding|TextFormatFlags.SingleLine).Width;
     if(rect.Width<need||!arenaLists[i].Visible)throw new Exception("Tab caption "+i+" "+rect.Width+"/"+need);
    }
   }
  }finally{list.Items.Remove(row);arenaTabs.SelectedIndex=0;Theme("Systemowy");OpenPage(0);}
 }
 static void CheckHeader(ListView list,int natural){
  int used=list.Columns.Cast<ColumnHeader>().Take(list.Columns.Count-1).Sum(c=>c.Width);
  int target=Math.Max(natural,list.ClientSize.Width-used);
  int actual=list.Columns[list.Columns.Count-1].Width;
  if(actual!=target)throw new Exception("Header fill "+actual+"/"+target+" in "+list.AccessibleName);
 }
 void Proofs(D data){
  if(!testing||Environment.GetEnvironmentVariable("MOON_CHECK_VIEWS")!="1")return;
  if(File.ReadAllText(FileAt(@"runs\last.txt")).Trim()!="20000101T000000000000Z")throw new InvalidOperationException("Synthetic data required");
  var dir=FileAt("validation");Directory.CreateDirectory(dir);
  surface.Dock=DockStyle.None;snap=data;batch=ReadBatch(120);
  foreach(var chart in plots)chart.data=(A)data["series"];
  count.Text="120 okien     ·     5 luk odczytu     ·     dane demonstracyjne";
  status.Text="Wstrzymano    ·    145 okien    ·    Ostatni pomiar 02:24 UTC    ·    Próba demonstracyjna";
  access.Text="Security   ·   zgoda na odczyt tylko w sesji";live.Text="Dane syntetyczne    /    Odtwarzanie zapisanej historii";
  var testSignal=AllCases(batch).First();
  var target=WindowRoute.From(batch.run,testSignal.number,testSignal.time,CaseKey(batch.run,testSignal),14,period.SelectedIndex);
  var proof=WindowAnalysis.Read(root,target,studio.AnalysisRules(),new D(),System.Threading.CancellationToken.None);
  int cases=0;var timer=Stopwatch.StartNew();
  foreach(var option in new[]{"Jasny","Ciemny","Kontrastowy"}){
   Theme(option);
   foreach(int w in new[]{720,1280,1366,1920,2560}){
    surface.Size=new Size(w,w==720?690:w*9/16);LayoutRail();
    foreach(int j in Enumerable.Range(0,labels9.Length)){
     OpenPage(j);PerformLayout();surface.PerformLayout();pages[j].PerformLayout();Refresh();
     cases++;if(!pages[j].Visible||pages[j].Width<360||pages[j].Height<180)throw new Exception("Layout "+w+"/"+j);
     if(j==ArenaPage)CheckHeader(arenaLists[0],540);
     if(j==8)studio.CheckChannelHeader();
     if(j==2){
      route=target;enlarged=true;fullWork=false;viewMode.SelectedIndex=0;
      PresentWindow(target,proof);work.PerformLayout();Refresh();
      var tools=work.Panel1.Controls.OfType<FlowLayoutPanel>().Single();
      foreach(Control b in tools.Controls)if(b.Visible&&!tools.ClientRectangle.Contains(b.Bounds))throw new Exception("Pasek okna "+w);
      if(w==1920)viewMode.SelectedIndex=2;
      if(!returnWork.Visible||!analysisText.Visible||analysisText.Width<180||analysisText.Height<48)
       throw new Exception("Układ okna "+w+" / "+analysisText.Size);
     }
     if((w!=1366&&w!=1920)||!new[]{0,2,14,10,HunterPage,8,ArenaPage}.Contains(j))continue;
     using(var frame=new Bitmap(surface.Width,surface.Height)){
      surface.DrawToBitmap(frame,surface.ClientRectangle);
      frame.Save(Path.Combine(dir,option+"-"+w+"-"+j+".png"),System.Drawing.Imaging.ImageFormat.Png);
     }
    }
   }
  }
  surface.Dock=DockStyle.Fill;Theme("Systemowy");OpenPage(0);
  using(var g=surface.CreateGraphics())using(var proc=Process.GetCurrentProcess())
   File.WriteAllText(Path.Combine(dir,"layout.txt"),"cases="+cases+" dpi="+g.DpiX+" wall_ms="+timer.ElapsedMilliseconds+" working_set="+proc.WorkingSet64+" handles="+proc.HandleCount);
 }
}
partial class Studio {
 public void CheckChannelHeader(){
  int total=history.Columns.Cast<ColumnHeader>().Sum(c=>c.Width);
  if(total<history.ClientSize.Width)throw new Exception("Kanały 72 h • brak wypełnienia nagłówka");
 }
 public void TrySettings(){
  if(!Journal.test||feeds.Count<2)throw new InvalidOperationException();
  var original=dir;string tmp=Path.Combine(Path.GetTempPath(),"los-check-"+Guid.NewGuid().ToString("N"));
  Directory.CreateDirectory(tmp);dir=tmp;
  try{
   var f=new Feed{Name="test",Cursor=3,Total=2};var candidate=f.Snapshot();candidate.Cursor=7;candidate.Total=6;
   bool failed=false;
   try{Feed.CommitBatch(new[]{f},new[]{candidate},()=>{throw new IOException("disk");});}catch(IOException){failed=true;}
   if(!failed||f.Cursor!=3||f.Total!=2)throw new Exception("cursor after write failure");
   string tmpFeed=Path.Combine(tmp,"event-test.jsonl");
   Feed.CommitBatch(new[]{f},new[]{candidate},()=>Feed.Append(tmpFeed,new[]{"{}"}));
   if(f.Cursor!=7||f.Total!=6||File.ReadAllLines(tmpFeed).Single()!="{}")throw new Exception("cursor after commit");
   DateTime beforeMarker=DateTime.UtcNow;
   string row="{\"batch\":\"example\"}";
   var pending=f.Snapshot();pending.Cursor=9;pending.Total=8;
   Action halfway=()=>{
    using(var reader=new StreamReader(new FileStream(tmpFeed,FileMode.Open,FileAccess.Read,FileShare.ReadWrite))){
     if(reader.ReadLine()!="{}"||reader.ReadLine()!=row||reader.ReadLine()!=null||f.Cursor!=7)
      throw new Exception("Feed published before receipt");
    }
   };
   bool interrupted=false;
   try{Feed.CommitBatch(new[]{f},new[]{pending},()=>Feed.Append(tmpFeed,new[]{row},"example",()=>{
    halfway();throw new IOException("simulated interruption");
   }));}catch(IOException){interrupted=true;}
   if(!interrupted||File.ReadAllLines(tmpFeed).Length!=1||f.Cursor!=7)throw new Exception("Feed rollback");
   Feed.CommitBatch(new[]{f},new[]{pending},()=>Feed.Append(tmpFeed,new[]{row},"example",()=>{
    halfway();System.Threading.Thread.Sleep(35);beforeMarker=DateTime.UtcNow;
   }));
   if(f.Cursor!=9||f.Total!=8||File.ReadAllLines(tmpFeed).Length!=3)throw new Exception("Feed retry");
   var marker=js.Deserialize<Dictionary<string,object>>(File.ReadAllLines(tmpFeed).Last());
   if((string)marker["commit"]!="example"||(int)marker["rows"]!=1||((string)marker["sha256"]).Length!=64||
      DateTime.Parse((string)marker["available"]).ToUniversalTime()<beforeMarker)throw new Exception("Feed confirmation");
   Page(1);liveList.Items[0].Selected=true;var a=feeds[0];RestoreDraft(a);
   int old=a.Normal;long cursor=a.Cursor;
   int target=old==300?old-1:old+1;
   slow.Value=target;fast.Value=Math.Min((int)fast.Value,target);
   string file=Path.Combine(tmp,"sources.json");Track("sources.json");
   File.WriteAllText(file,"[]");
   bool conflict=false;try{ApplyFeed();}catch(IOException){conflict=true;}
   if(!conflict||a.Normal!=old||a.Cursor!=cursor||slow.Value!=target||File.ReadAllText(file)!="[]")throw new Exception("Apply conflict");
   Track("sources.json");ApplyFeed();
   var saved=js.Deserialize<List<Feed>>(File.ReadAllText(file));
   if(a.Normal!=target||saved[0].Normal!=target||a.Cursor!=cursor)throw new Exception("Apply commit");
   a.Normal=old;RestoreDraft(a);
  }finally{dir=original;Track("sources.json");Directory.Delete(tmp,true);}
 }
}

partial class Studio {
 void WaitForIsolatedRead(){
  if(!Journal.test)throw new InvalidOperationException();
  var timer=Stopwatch.StartNew();
  if(!busy)return;
  // Keep the existing UI thread and its controls alive between test reads.
  // Exiting an Application.Run loop can tear down the WinForms thread context.
  while(busy&&timer.ElapsedMilliseconds<=9000){
   Application.DoEvents();
   if(busy)System.Threading.Thread.Sleep(10);
  }
  if(busy)throw new Exception("Test snapshot timeout "+requested+" / "+testReadPhase+" / "+range.Text);
 }
 public void CheckRangeUpdates(){
  if(!Journal.test||rows.Count!=120)throw new InvalidOperationException();
  var previousContext=System.Threading.SynchronizationContext.Current;
  using(var uiContext=new WindowsFormsSynchronizationContext()){
   System.Threading.SynchronizationContext.SetSynchronizationContext(uiContext);
   try{CheckRangeUpdatesCore();}finally{System.Threading.SynchronizationContext.SetSynchronizationContext(previousContext);}
  }
 }
 void CheckRangeUpdatesCore(){
  int id=(int)((A)rows[0])[0];
  Locate(id.ToString());
  UpdateRows();RangeIndex=0;RangeIndex=3;
  WaitForIsolatedRead();
  if(rows.Count!=145||held!=id||window.SelectedIndex!=145-id||map.index!=id-1)
   throw new Exception("Stale response 120/15/360 "+rows.Count+" "+window.SelectedIndex+" "+headline.Text);
  RangeIndex=0;WaitForIsolatedRead();
  if(held!=id||rows.Count!=15||window.SelectedIndex!=-1||map.index!=-1||!headline.Text.Contains("poza zakresem"))
   throw new Exception("Missing pin "+rows.Count+" "+held+" "+window.SelectedIndex+" "+map.index+" / requested="+requested+" / selected="+range.SelectedIndex+" / phase="+testReadPhase+" / headline="+headline.Text);
  RefreshCoverage();
  if(coverageList.Items.Count!=0||!coverageSummary.Text.Contains("poza zakresem"))throw new Exception("Stale coverage");
  RangeIndex=2;WaitForIsolatedRead();
  if(held!=id||rows.Count!=120||map.index!=0)throw new Exception("Pin lost");
  held=0;updating=true;window.SelectedIndex=0;updating=false;SelectNode(rules.Count-1);
  headline.Text="Śledź najnowsze   ·   #145";
 }
}
partial class Trend {
 internal static void CheckDenseChart(){
  using(var chart=new Trend("Test",2,Color.Teal)){
   chart.Width=348;chart.Height=180;
   int jumped=0;chart.jump=id=>jumped=id;
   var origin=new DateTime(2001,1,1,0,0,0,DateTimeKind.Utc);
   for(int i=1;i<=4320;i++)chart.data.Add(new A{i,origin.AddMinutes(i).ToString("o"),i%3,4});
   if(chart.Pick(18)!=0||chart.Pick(330)!=4319)throw new Exception("Chart endpoints");
   int first,last;
   chart.Interval(180,out first,out last);
   if(last<=first||chart.Pick(180)<first||chart.Pick(180)>last)throw new Exception("Chart bucket");
   chart.OnKeyDown(new KeyEventArgs(Keys.Home));chart.OnKeyDown(new KeyEventArgs(Keys.Enter));
   if(jumped!=1)throw new Exception("Chart home");
   chart.OnKeyDown(new KeyEventArgs(Keys.End));chart.OnKeyDown(new KeyEventArgs(Keys.Enter));
   if(jumped!=4320)throw new Exception("Chart end");
   chart.data.Clear();chart.OnKeyDown(new KeyEventArgs(Keys.Enter));
   if(jumped!=4320)throw new Exception("Chart empty");
  }
 }
}
