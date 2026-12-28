using System;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using D=System.Collections.Generic.Dictionary<string,object>;
using A=System.Collections.ArrayList;

partial class Tray {
 readonly WindowGraph neighbour=new WindowGraph();
 readonly WindowAnalysisCache windowCache=new WindowAnalysisCache();
 readonly SplitContainer work=new SplitContainer{Dock=DockStyle.Fill,Panel2Collapsed=true,SplitterWidth=7,AccessibleName="Proporcje listy i analizy"};
 readonly Picker viewMode=new Picker(),pickerSignal=new Picker(),knowledge=new Picker(),variantChannel=new Picker();
 readonly TreeView dependencies=new TreeView{Dock=DockStyle.Top,Height=164,HideSelection=false,AccessibleName="Wejścia i wyniki"};
 readonly TextBox analysisText=Box(),lookFor=new TextBox{Width=145,AccessibleName="Filtr tekstu, ID lub poziomu"};
 readonly TextBox groupId=new TextBox{Width=75,AccessibleName="ID/poziom, puste zasłania odczyt"};
 readonly NumericUpDown groupCount=new NumericUpDown{Width=75,Maximum=4096,AccessibleName="Liczba zdarzeń"};
 readonly NumericUpDown variantNumber=new NumericUpDown{Width=86,Minimum=1,Maximum=Int32.MaxValue,AccessibleName="Numer okna wariantu"};
 readonly CheckBox blindMode=new CheckBox{Text="Próba ślepa",AutoSize=true};
 Label analysisTitle,analysisInfo;
 FlowLayoutPanel workTop,workLinks,workVariant;
 Button wide,expand,reset,returnWork;
 WindowRoute route;
 WindowAnalysis analysis;
 int generation,preferredWidth;
 string variantText,aiText,investigationText,exportText,selectedNode;
 bool openingSignal;
 bool enlarged,fullWork,buildingWork,layingOut;
 CancellationTokenSource job;
 List<Rule> activeRules;
 string[] viewNames={"Wniosek","Zdarzenia i czas","Relacje i warstwy","Reguły i porównanie","Hipotezy AI","Dowody i log","Sprawa i historia","Dochodzenie autonomiczne"};

 void BuildAnalysis(){
  var host=pages[2];
  foreach(Control c in host.Controls.Cast<Control>().ToArray())work.Panel1.Controls.Add(c);
  host.Controls.Add(work);
  var panel=new Panel{Dock=DockStyle.Fill,AutoScroll=true,Padding=new Padding(10,0,4,0),AutoScrollMinSize=new Size(0,395)};
  work.Panel2.Controls.Add(panel);
  analysisText.AccessibleName="Treść analizy okna";analysisText.MaxLength=0;
  panel.Controls.Add(analysisText);panel.Controls.Add(dependencies);panel.Controls.Add(neighbour);
  neighbour.SelectObject=id=>{selectedNode=id;ShowNode();};
  dependencies.BorderStyle=BorderStyle.None;
  workVariant=Tools(51);panel.Controls.Add(workVariant);
  variantChannel.Items.AddRange(Engine.Names.Take(4).ToArray());variantChannel.SelectedIndex=0;
  variantChannel.DropDownStyle=ComboBoxStyle.DropDownList;variantChannel.Width=116;
  variantChannel.AccessibleName="Źródło wariantu";
  workVariant.Controls.AddRange(new Control[]{variantNumber,variantChannel,groupId,groupCount});
  ButtonFor(workVariant,"Symulacja",Variant);
  workLinks=Tools(50);panel.Controls.Add(workLinks);
  analysisInfo=Line("",30,gold);panel.Controls.Add(analysisInfo);
  foreach(var box in new[]{viewMode,knowledge,pickerSignal}){
   box.DropDownStyle=ComboBoxStyle.DropDownList;box.Dock=DockStyle.Top;box.DropDownWidth=550;
   panel.Controls.Add(box);
  }
  viewMode.AccessibleName="Widok";viewMode.Items.AddRange(viewNames);viewMode.SelectedIndex=0;
  knowledge.AccessibleName="Granica wiedzy";knowledge.Items.AddRange(new[]{"W chwili wskazania","Co wiemy dziś · późniejszy odczyt"});knowledge.SelectedIndex=0;
  pickerSignal.AccessibleName="Wskazanie i podstawa";
  analysisTitle=Line("",52,aqua,11);work.Panel2.Controls.Add(analysisTitle);
  workTop=Tools(48);work.Panel2.Controls.Add(workTop);
  returnWork=WorkButton(workTop,"Wróć",ReturnAnalysis);
  expand=WorkButton(workTop,"Rozwiń analizę",()=>SizeAnalysis(!enlarged,false));
  wide=WorkButton(workTop,"Cały obszar",()=>SizeAnalysis(true,!fullWork));
  reset=WorkButton(workTop,"Proporcje",()=>{preferredWidth=0;SizeAnalysis(true,false);});
  WorkButton(workTop,"Odśwież wynik",()=>{if(route!=null)LoadWindow(route,true);});
  WorkButton(workTop,"Anuluj",()=>{CancelWork();analysisInfo.Text="Anulowano żądanie.";});
  viewMode.SelectedIndexChanged+=(s,e)=>{if(!buildingWork){exportText=null;variantText=null;lookFor.Clear();RenderWork();}};
  knowledge.SelectedIndexChanged+=(s,e)=>{if(!buildingWork)RenderWork();};
  pickerSignal.SelectedIndexChanged+=(s,e)=>{
   if(buildingWork||route==null)return;
   CancelWork();var b=pickerSignal.SelectedItem as BasisChoice;
   route.Case=b==null?null:b.key;route.Basis=b==null?null:b.basis;selectedNode=null;investigationText=aiText=variantText=exportText=null;
   RenderWork();
  };
  dependencies.AfterSelect+=(s,e)=>{if(!buildingWork&&e.Node.Tag!=null){selectedNode=(string)e.Node.Tag;ShowNode();}};
  lookFor.TextChanged+=(s,e)=>{if(!buildingWork)ShowContent();};
  work.TabStop=true;work.KeyDown+=(s,e)=>{
   if(!enlarged||work.Panel1Collapsed||!(e.KeyCode==Keys.Left||e.KeyCode==Keys.Right))return;
   preferredWidth=Math.Max(Logical(620),Math.Min(work.Width-Logical(420)-7,work.Width-work.SplitterDistance+(e.KeyCode==Keys.Left?24:-24)));
   FitWork();e.Handled=true;
  };
  work.SplitterMoved+=(s,e)=>{if(enlarged&&!layingOut&&!work.Panel1Collapsed&&!work.Panel2Collapsed)preferredWidth=work.Width-work.SplitterDistance;};
  work.SizeChanged+=(s,e)=>{if(route!=null)FitWork();};
  workTop.TabIndex=0;pickerSignal.TabIndex=1;knowledge.TabIndex=2;viewMode.TabIndex=3;
  dependencies.TabIndex=4;analysisText.TabIndex=5;workLinks.TabIndex=6;workVariant.TabIndex=7;
  FormClosed+=(s,e)=>CancelWork();
 }
 Button WorkButton(FlowLayoutPanel row,string title,Action action){
  ButtonFor(row,title,action);var b=(Button)row.Controls[row.Controls.Count-1];Skin.Apply(b);return b;
 }
 int Logical(int n){return (int)Math.Round(n*Font.Height/19.0);}
 void FitWork(){
  if(layingOut||route==null||work.Width<100)return;
  layingOut=true;
  try{
   bool solo=fullWork||work.Width<Logical(1080);
   work.Panel1MinSize=25;work.Panel2MinSize=25;
   work.Panel2Collapsed=false;work.Panel1Collapsed=solo;
   if(!solo){
    int w=enlarged?Math.Max(Logical(620),preferredWidth>0?preferredWidth:work.Width*3/5):Math.Min(Logical(480),Math.Max(Logical(360),work.Width/3));
    work.Panel1MinSize=25;work.Panel2MinSize=25;
    work.SplitterDistance=Math.Max(Logical(420),work.Width-w-7);
    work.Panel1MinSize=Logical(420);work.Panel2MinSize=Logical(enlarged?620:360);
   }
   work.IsSplitterFixed=!enlarged;wide.Visible=reset.Visible=enlarged&&work.Width>=Logical(1080);
   returnWork.Text=route.Origin==2?"Wróć do listy":"Wróć";
   expand.Text=enlarged?"Zwiń":"Rozwiń analizę";wide.Text=fullWork?"Podział":"Cały obszar";
   foreach(var row in new[]{workTop,workLinks,workVariant}){
    row.AutoScroll=false;row.WrapContents=true;
    row.Height=Math.Max(42,row.GetPreferredSize(new Size(Math.Max(200,row.ClientSize.Width),0)).Height);
   }
   neighbour.Height=Math.Max(72,Math.Min(Logical(150),work.Height/5));
   dependencies.Height=Math.Max(68,Math.Min(Logical(162),work.Height/6));
   var list=tables["trace"];
   if(!solo&&list.SelectedItems.Count==1&&list.SelectedItems[0].Text==route.Number.ToString())list.SelectedItems[0].EnsureVisible();
   ((Panel)analysisText.Parent).AutoScrollMinSize=new Size(0,Math.Max(365,analysisText.Top+140));
  }finally{layingOut=false;}
 }
 void SizeAnalysis(bool open,bool entire){
  enlarged=open;fullWork=entire;FitWork();RenderWork();
 }
 void CancelWork(){
  generation++;if(job!=null){job.Cancel();job.Dispose();job=null;}
 }
 void CloseAnalysis(){
  CancelWork();route=null;analysis=null;
  work.Panel1Collapsed=false;work.Panel2Collapsed=true;
  if(current==2&&tables["trace"].CanFocus)tables["trace"].Focus();
 }
 void ReturnAnalysis(){
  int origin=route==null?2:route.Origin;
  CloseAnalysis();if(origin!=2)Back();
 }
 void WorkEscape(){
  if(exportText!=null||variantText!=null||selectedNode!=null){exportText=variantText=selectedNode=null;RenderWork();}
  else if(enlarged)SizeAnalysis(false,false);else CloseAnalysis();
 }
 void FromSignal(Signal x,Observation point){
  if(!CurrentBatch()||(x==null&&point==null)){Say("Wybierz sprawę lub odśwież próbę.");return;}
  if(x!=null&&(!AllCases(batch).Contains(x)||(x.id!=null&&CaseKey(batch.run,x)!=x.id))){Say("Nieaktualne wskazanie.");return;}
  var next=WindowRoute.From(batch.run,x!=null?x.number:point.number,x!=null?x.time:point.time,x==null?null:CaseKey(batch.run,x),current,period.SelectedIndex);
  next.Episode=focusEpisode;
  Remember();openingSignal=true;try{FocusRow(next.Number);}finally{openingSignal=false;}OpenAnalysis(next,true);
 }
 void TraceSelection(int id,bool open){
  if(!snap.ContainsKey("series")||!snap.ContainsKey("run")){Say("Brak bieżącej historii.");return;}
  var rows=((A)snap["series"]).Cast<A>().Where(a=>(int)a[0]==id).ToArray();
  if(rows.Length!=1){Say("Brak jednoznacznego okna w tym zakresie.");return;}
  var next=WindowRoute.From((string)snap["run"],id,(string)rows[0][1],null,2,period.SelectedIndex);
  OpenAnalysis(next,open);
 }
 void OpenAnalysis(WindowRoute next,bool open){
  drawer.Visible=false;route=next;enlarged=open;fullWork=false;
  FitWork();LoadWindow(next,false);
  if(open||work.Panel1Collapsed)returnWork.Focus();
 }
 bool ActiveWindow(WindowRoute next,int gen){
  if(IsDisposed||route!=next||gen!=generation||current!=2)return false;
  try{return next.Run==Path.GetFileName(ReadRun())&&next.Range==period.SelectedIndex;}catch{return false;}
 }
 async void LoadWindow(WindowRoute next,bool force){
  if(testing&&!(SynchronizationContext.Current is WindowsFormsSynchronizationContext))SynchronizationContext.SetSynchronizationContext(new WindowsFormsSynchronizationContext());
  CancelWork();job=new CancellationTokenSource();var token=job.Token;
  int gen=next.Generation=generation;
  analysis=null;buildingWork=true;
  try{
   investigationText=aiText=variantText=exportText=selectedNode=null;
   lookFor.Clear();groupId.Clear();variantNumber.Maximum=next.Number;variantNumber.Value=next.Number;
   pickerSignal.Items.Clear();viewMode.SelectedIndex=knowledge.SelectedIndex=0;
   analysisTitle.Text="Analiza okna #"+next.Number;
   analysisInfo.Text="Odtwarzanie danych…";analysisText.Text="Oczekiwanie na spójną migawkę.";
   dependencies.Hide();neighbour.Hide();workLinks.Hide();workVariant.Hide();pickerSignal.Hide();
  }finally{buildingWork=false;}
  try{
   var rules=studio.AnalysisRules();activeRules=rules;
   var cacheKey=next.Identity+"|"+DigestCase(WindowAnalysis.Json().Serialize(rules))+"|"+(batch==null?"":batch.last.ToString());
   var result=force?null:windowCache.Find(cacheKey);
   if(result==null){
    await Task.Delay(100,token);
    result=await Task.Run(()=>WindowAnalysis.Read(root,next,rules,new D(),token),token);
    if(!result.pending&&!token.IsCancellationRequested)windowCache.Add(cacheKey,result);
   }
   if(!ActiveWindow(next,gen)){if(gen==generation)analysisInfo.Text="Próba lub zakres uległy zmianie.";return;}
   if(!next.Matches(result))throw new IOException("Nie odtworzono klucza. Wybierz ponownie.");
   PresentWindow(next,result);
  }catch(Exception e){if(!IsDisposed&&gen==generation){analysisInfo.Text="Nie udało się odtworzyć wskazania.";analysisText.Text=e.Message;}}
 }
 void PresentWindow(WindowRoute next,WindowAnalysis result){
  if(!next.Matches(result))throw new IOException("Niezgodny klucz okna.");
  if(InvokeRequired)throw new InvalidOperationException("Analiza poza wątkiem formularza");
  analysis=result;buildingWork=true;
  try{
   pickerSignal.Items.Clear();pickerSignal.Items.Add("Wszystkie wskazania · "+result.choices.Select(x=>x.key).Distinct().Count()+" spraw");
   pickerSignal.Items.AddRange(result.choices);
   int pos=Array.FindIndex(result.choices,x=>x.key==next.Case&&(next.Basis==null||x.basis==next.Basis));
   pickerSignal.SelectedIndex=pos+1;
   next.Basis=pos<0?null:result.choices[pos].basis;
   var time=DateTimeOffset.Parse(next.Utc);
   var elapsed=DateTimeOffset.UtcNow-time;
   string age=elapsed.TotalSeconds<0?"czas w przyszłości":elapsed.Days>0?elapsed.Days+" d "+elapsed.Hours+" h":elapsed.ToString(@"hh\:mm\:ss");
   analysisTitle.Text="Okno #"+next.Number+"   ·   "+time.ToLocalTime().ToString("dd.MM.yyyy HH:mm:ss zzz")+"\r\n"+time.UtcDateTime.ToString("HH:mm:ss")+" UTC   ·   wiek przy otwarciu "+age;
  }finally{buildingWork=false;}
  RenderWork();
 }
 void RenderWork(){
  if(route==null||analysis==null)return;
  buildingWork=true;
  try{
   int v=enlarged?viewMode.SelectedIndex:0;
   viewMode.Visible=knowledge.Visible=enlarged;pickerSignal.Visible=true;
   workVariant.Visible=v==3;dependencies.Visible=neighbour.Visible=v==2;
   workLinks.Controls.Remove(lookFor);workLinks.Controls.Remove(blindMode);
   while(workLinks.Controls.Count>0)workLinks.Controls[0].Dispose();
   workLinks.Visible=enlarged;
   analysisInfo.Text="Rekonstrukcja  ·  "+analysis.hash.Substring(0,12)+"  ·  "+(route.Basis??"całe okno");
   if(v==0){
    WorkButton(workLinks,"Dochodzenie AI",()=>{viewMode.SelectedIndex=7;Extra(true,true,false,true);});
    WorkButton(workLinks,"Pokaż dowody",()=>viewMode.SelectedIndex=2);
    WorkButton(workLinks,"Przejdź do sprawy",()=>CaseFromWork(false));
   }else if(v==2){
    WorkButton(workLinks,"Warstwy",()=>{selectedNode=null;ShowContent();});
    WorkButton(workLinks,"Pełny graf",()=>BuildTree(false));
    WorkButton(workLinks,"Ślad alertu",()=>BuildTree(true));
    WorkButton(workLinks,"+",()=>TreeSize(1));WorkButton(workLinks,"−",()=>TreeSize(-1));WorkButton(workLinks,"Dopasuj",()=>TreeSize(0));
    BuildTree(true);
   }else if(v==4){
    WorkButton(workLinks,"Dochodzenie autonomiczne",()=>{viewMode.SelectedIndex=7;});
    workLinks.Controls.Add(blindMode);WorkButton(workLinks,"Porównaj hipotezy AI",()=>Extra(true));
   }else if(v==7){
    var consolidated=WorkButton(workLinks,WindowHypotheses.ConsolidatedLabel,()=>Extra(true,true,false,true));
    consolidated.Enabled=!analysis.pending;
    consolidated.AccessibleDescription="Ustalenia, braki i doradcze hipotezy AI dla wybranego okna. Bez reakcji automatycznej.";
    var experiment=WorkButton(workLinks,WindowHypotheses.ExperimentalLabel,()=>Extra(true,true,true));
    experiment.Enabled=!analysis.pending&&!String.IsNullOrEmpty(route.Case)&&!String.IsNullOrEmpty(route.Basis);
    experiment.AccessibleDescription="Jawny tryb badawczy I1 dla wybranej sprawy. Bez automatycznej reakcji.";
    if(investigationText!=null)WorkButton(workLinks,"Kopiuj raport",()=>{try{Clipboard.SetText(investigationText);}catch(Exception e){analysisInfo.Text=e.Message;}});
   }else if(v==6){
    WorkButton(workLinks,"Otwórz sprawę",()=>CaseFromWork(false));WorkButton(workLinks,"Dołącz do szkicu",()=>CaseFromWork(true));
   }else{
    workLinks.Controls.Add(lookFor);
    if(v==5){
     WorkButton(workLinks,"Podgląd skrócony",()=>PreviewExport(true));
     WorkButton(workLinks,"Pełny lokalny",()=>PreviewExport(false));
     if(exportText!=null){
      WorkButton(workLinks,"Kopiuj",()=>{try{Clipboard.SetText(exportText);}catch(Exception e){analysisInfo.Text=e.Message;}});
      WorkButton(workLinks,"Zapisz",WriteWindow);
     }
    }
   }
   if(v==2&&selectedNode!=null)ShowNode();else ShowContent();FitWork();
  }finally{buildingWork=false;}
 }
 void TreeSize(int step){
  neighbour.Font=dependencies.Font=step==0?Font:new Font(Font.FontFamily,Math.Min(18,Math.Max(8,dependencies.Font.Size+step)));
 }
 List<string[]> GraphLinks(){
  var links=analysis.edges.ToList();
  for(int j=0;j<analysis.engine.Length;j++){
   foreach(int parent in analysis.engine[j].inputs)links.Add(new[]{"engine/"+parent,"engine/"+j});
   if(j<4)links.Add(new[]{"src/"+j,"engine/"+j});
  }
  return links;
 }
 void BuildTree(bool path){
  var links=GraphLinks();
  var origins=links.Where(x=>x[0].StartsWith("src/")&&x[1].StartsWith("rule/")&&analysis.choices.Any(c=>x[1]=="rule/"+c.basis))
   .GroupBy(e=>e[0]).Where(g=>g.Count()>1).Select(g=>g.Key).ToList();
  var seen=new HashSet<string>();var queueNodes=new Queue<string>();
  if(path&&route.Basis!=null){
   queueNodes.Enqueue("rule/"+route.Basis);
   foreach(var edge in links.Where(x=>x[0]=="rule/"+route.Basis))seen.Add(edge[1]);
   while(queueNodes.Count>0){string id=queueNodes.Dequeue();if(seen.Add(id))foreach(var e in links.Where(z=>z[1]==id))queueNodes.Enqueue(e[0]);}
  }else seen.UnionWith(analysis.objects.Keys);
  dependencies.BeginUpdate();dependencies.Nodes.Clear();
  foreach(string id in analysis.objects.Keys.Where(seen.Contains).OrderByDescending(x=>x.StartsWith("signal/")).ThenBy(x=>x)){
   var node=dependencies.Nodes.Add(id);node.Tag=id;
   if(id=="rule/"+route.Basis){node.ForeColor=Skin.Accent;}
   if(origins.Contains(id)){node.Text+="   ·   wspólne źródło";node.ForeColor=Skin.Warn;}
   foreach(var edge in links.Where(x=>x[1]==id||x[0]==id)){
    bool source=edge[1]==id;string other=edge[source?0:1];
    node.Nodes.Add((source?"Wejście   ":"Wpływa na   ")+other).Tag=other;
   }
  }
  dependencies.EndUpdate();
  string pivot=selectedNode??(route.Basis==null?"src/0":"rule/"+route.Basis);
  neighbour.FocusOn(pivot,links);
  analysisInfo.Text="Węzły "+seen.Count+" / "+analysis.objects.Count+"  ·  rozwijaj strzałkami";
 }
 void ShowNode(){
  if(selectedNode==null||analysis==null)return;
  string id=selectedNode;neighbour.FocusOn(id,GraphLinks());
  analysisInfo.Text="Węzeł   ·   "+id+"   ·   strzałki prowadzą od wejść do wyników";
  string[] directions={"Od czego zależy","Na co wpływa"};
  var parts=new List<string>{id,analysis.objects[id]};
  for(int j=0;j<2;j++)parts.Add(directions[j]+" · "+String.Join(", ",GraphLinks().Where(e=>e[1-j]==id).Select(e=>e[j])));
  analysisText.Text=String.Join("\r\n\r\n",parts);
 }
 void ShowContent(){
  if(analysis==null||route==null)return;
  int v=enlarged?viewMode.SelectedIndex:0;
  string body=v==7?(investigationText??"Wybierz Raport operatorski K3: ustalenia, braki, następne sprawdzenie i hipotezy AI."):enlarged?analysis.pages[v]:analysis.preview;
  if(v==0&&route.Case!=null){
   var selected=pickerSignal.SelectedItem as BasisChoice;
   if(selected!=null)body="Wybrana podstawa   ·   "+selected.title+"\n\nCałe okno\n"+body;
  }
  if(v==4&&aiText!=null)body=aiText+"\n"+body;
  if(v==3&&variantText!=null)body=variantText+"\n"+body;
  if(v==6){
   if(route.Case==null)body="Wybierz jedno wskazanie, aby obsłużyć sprawę.\n"+body;
   else body="Sprawa "+route.Case+"\n"+(entries.ContainsKey(route.Case)?String.Join("\n",entries[route.Case].Select(x=>x.utc+"  "+x.state+"  "+x.text)):"Brak wpisów operatora.")+"\n"+body;
  }
  if(enlarged&&knowledge.SelectedIndex==1&&(v==0||v==1))body+="\n\nPóźniejsze obserwacje · bez zamykania sprawy\n"+analysis.later;
  if(v==5&&exportText!=null)body=exportText;
  else if((v==1||v==3||v==5)&&lookFor.TextLength>0)body=String.Join("\n",body.Split('\n').Where(x=>x.IndexOf(lookFor.Text,StringComparison.OrdinalIgnoreCase)>=0));
  analysisText.Text=body.Length==0?"Brak dopasowania w widoku.":body.Replace("\r","").Replace("\n","\r\n");
  analysisText.Select(0,0);
  if(selectedNode!=null&&exportText==null&&(v==1||v==3||v==5)){
   var marker=selectedNode;
   int pos=analysisText.Text.IndexOf(marker,StringComparison.Ordinal);
   if(pos>=0){analysisText.HideSelection=false;analysisText.Select(pos,marker.Length);}
   else analysisInfo.Text=marker+"   ·   brak w tej projekcji lub filtrze";
  }
  analysisText.ScrollToCaret();
 }
 void PreviewExport(bool redact){
  exportText=redact?analysis.redacted:analysis.record;
  RenderWork();analysisInfo.Text=redact?"Skrót bez identyfikatorów i liczb · bez odtworzenia":"Prywatny rekord ze szczegółami · tylko lokalnie";
 }
 void WriteWindow(){
  if(exportText==null)return;
  try{
   string dir=FileAt("diagnostics/window-exports");Directory.CreateDirectory(dir);
   string file=Path.Combine(dir,Guid.NewGuid().ToString("N")+".json");
   using(var stream=new FileStream(file,FileMode.CreateNew,FileAccess.Write))
   using(var writer=new StreamWriter(stream,new System.Text.UTF8Encoding(false)))writer.Write(exportText);
   if(File.ReadAllText(file)!=exportText)throw new IOException("Brak potwierdzenia zapisu");
   analysisInfo.Text="Zapisano w diagnostics/window-exports";analysisText.Text=file+"\r\n"+analysisText.Text;
  }catch(Exception e){analysisInfo.Text=e.Message;}
 }
 void CaseFromWork(bool attach){
  if(!CurrentBatch()||route==null||route.Run!=batch.run||route.Case==null){analysisInfo.Text="Wybierz dokładną sprawę w aktualnej próbie.";return;}
  var x=route;var data=analysis;
  if(AllCases(batch).Count(s=>CaseKey(batch.run,s)==x.Case)!=1){analysisInfo.Text="Sprawa poza zakresem. Poszerz historię.";return;}
  CaseFor(x.Number,x.Case);
  if(activeId!=x.Case||chosen==null)return;
  cardTabs.SelectedIndex=2;
  if(attach){
   string quote="WindowAnalysis/1 "+data.hash+" · "+x.Basis+" · "+pickerSignal.Text;
   if(!noteInput.Text.Contains(quote))noteInput.AppendText("\r\n"+quote);
   Remember();caseStatus.Text="Dodano odniesienie do szkicu. Sprawdź przed zapisaniem.";
  }
  noteInput.Focus();
 }
 void Variant(){Extra(false);}
 async void Extra(bool ai,bool autonomous=false,bool experimental=false,bool consolidated=false){
  if(route==null||analysis==null)return;
  if(experimental&&(!ai||!autonomous||analysis.pending||String.IsNullOrEmpty(route.Case)||String.IsNullOrEmpty(route.Basis))){
   analysisInfo.Text="Eksperyment wymaga wybranej sprawy i podstawy.";return;
  }
  if(ai&&!autonomous&&(Running()||!File.Exists(FileAt("STOP")))){analysisInfo.Text="AI dostępne na zatrzymanym archiwum. Bez wywołań.";return;}
  CancelWork();job=new CancellationTokenSource();var token=job.Token;int gen=generation;
  var next=route;var data=analysis;var rules=activeRules;
  var opts=new D{{"mode","variant"},{"number",(int)variantNumber.Value},{"channel",variantChannel.SelectedIndex},
    {"group",groupId.TextLength==0?null:groupId.Text.Trim()},{"count",(int)groupCount.Value},{"hash",data.hash}};
  bool blind=blindMode.Checked;
  if(autonomous){investigationText=null;analysisText.Text=(experimental?"EKSPERYMENT I1 · ":"")+"Odczyt dzienników Windows · dwa modele · kontrola hipotez · bez zmian w historii…";}
  analysisInfo.Text=ai?"Dwa niezależne zapytania…":"SYMULACJA · puste ID zasłania kanał…";
  try{
   var result=await Task.Run(()=>ai?WindowHypotheses.Compare(root,next,rules,data.hash,blind,next.Origin==HunterPage,token,autonomous,experimental,consolidated):
                                     WindowAnalysis.Read(root,next,rules,opts,token),token);
   if(!ActiveWindow(next,gen))return;
   if(autonomous)investigationText=(experimental?"EKSPERYMENT I1 · wynik doradczy, bez automatycznej reakcji\n":"")+result.text;else if(ai)aiText="Hipotezy · interpretacja wymaga weryfikacji\n"+result.text;else variantText=result.text;
   RenderWork();
  }catch(Exception e){if(!IsDisposed&&gen==generation){analysisInfo.Text=e.Message;if(autonomous){investigationText=(experimental?"EKSPERYMENT I1 · ":"")+"HOLD · "+e.Message;RenderWork();}}}
 }
}

partial class Tray {
 void WaitForWindow(){
  var wait=Stopwatch.StartNew();
  while(analysis==null&&wait.ElapsedMilliseconds<15000&&!analysisInfo.Text.StartsWith("Nie udało")){Application.DoEvents();Thread.Sleep(5);}
  if(analysis==null)throw new Exception("Brak analizy "+analysisInfo.Text+" "+analysisText.Text);
 }
 void CheckSelectedWindow(ListViewItem item){
  WaitForWindow();
  if(route==null||route.Number.ToString()!=item.Text||!route.Matches(analysis)||!analysisText.Visible||enlarged)
   throw new Exception("Wybór okna");
  CloseAnalysis();
 }
 void CheckWindowAnalysis(D data){
  batch=ReadBatch(120);
  var first=AllCases(batch).FirstOrDefault();
  if(first==null){if(batch.last>=120)throw new Exception("Brak próbki alarmu");return;}
  OpenPage(14);string key=CaseKey(batch.run,first);
  var next=WindowRoute.From(batch.run,first.number,first.time,key,14,period.SelectedIndex);
  WindowAnalysis result=WindowAnalysis.Read(root,next,studio.AnalysisRules(),new D(),CancellationToken.None);
  if(!next.Matches(result)||result.engine.Length<12||result.hash.Length!=64||!result.record.Contains("WindowAnalysis/1"))throw new Exception("Analiza • tożsamość");
  if(Environment.GetEnvironmentVariable("MOON_CHECK_LIVE_RECONSTRUCTION")=="1"){
   var opts=new D{{"mode","reconstruct"},{"hash",result.hash}};
   var live=WindowAnalysis.Read(root,next,studio.AnalysisRules(),opts,CancellationToken.None);
   if(String.IsNullOrWhiteSpace(live.text)||!live.text.Contains("Snapshot SHA256: "+result.hash))throw new Exception("F09 dochodzenie E2E");
   File.WriteAllText(Path.Combine(root,"check-f09-live.txt"),"F09 C# / Python / modele lokalne / SHA: PASS");
  }
  var other=WindowRoute.From("other",first.number,first.time,key,14,next.Range);
  if(other.Matches(result))throw new Exception("Analiza • próby");
  CaseFor(first.number,key);
  var saved=noteInput.Text;noteInput.Text="Szkic ŁÓŚ";
  FromSignal(chosen,null);WaitForWindow();
  if(current!=2||!enlarged||route.Case!=key||route.Basis==null||!route.Matches(analysis))throw new Exception("Trasa alertu "+current+" "+enlarged+" "+(route.Case==key)+" "+route.Basis+" "+route.Matches(analysis)+" "+analysisInfo.Text+" "+pickerSignal.Items.Count+" "+pickerSignal.SelectedIndex);
  SizeAnalysis(false,false);
  if(work.Panel2Collapsed||!analysisText.Text.Contains("Priorytet hosta"))throw new Exception("Analiza • podgląd");
  SizeAnalysis(true,false);
  for(int j=0;j<8;j++){
   viewMode.SelectedIndex=j;
   if(analysisText.TextLength<5||!analysisText.Visible)throw new Exception("Analiza • karta "+j);
   if(j==2){
    if(dependencies.Nodes.Count==0||!neighbour.Visible)throw new Exception("Analiza • graf");
    neighbour.SelectObject("src/0");if(!analysisText.Text.Contains("Na co wpływa"))throw new Exception("Węzeł");
    viewMode.SelectedIndex=5;if(analysisText.SelectedText!="src/0")throw new Exception("Położenie w logu");
    selectedNode=null;
   }
  }
  viewMode.SelectedIndex=7;
  investigationText="F07-REPORT-A";aiText="F07-ARCHIVE-B";RenderWork();
  if(analysisText.Text!="F07-REPORT-A")throw new Exception("F07 isolation");
  viewMode.SelectedIndex=4;
  if(analysisText.Text.Contains("F07-REPORT-A")||!analysisText.Text.Contains("F07-ARCHIVE-B"))throw new Exception("F07 archive");
  viewMode.SelectedIndex=7;
  if(analysisText.Text!="F07-REPORT-A")throw new Exception("F07 return");
  investigationText=null;aiText=null;RenderWork();
  if(analysisText.Text.Contains("F07-REPORT-A"))throw new Exception("F07 reset");
  File.WriteAllText(FileAt("check-f07.txt"),"F07 isolation / archive / return / reset: 4/4 PASS");
  // Actual button, actual C# / Python pipe; stale synthetic snapshot must
  // be rejected before any Windows log or model inspection.
  var k3Button=workLinks.Controls.OfType<Button>().Single(b=>b.Text==WindowHypotheses.ConsolidatedLabel);
  if(!k3Button.Enabled)throw new Exception("K3 raport operatorski niedostępny");
  var experimentButton=workLinks.Controls.OfType<Button>().Single(b=>b.Text==WindowHypotheses.ExperimentalLabel);
  if(!experimentButton.Enabled||route.Case!=key||String.IsNullOrEmpty(route.Basis))throw new Exception("I1 explicit selection");
  if(!Equals(WindowHypotheses.RequestOptions(route,analysis.hash,false,false,true,false)["mode"],"reconstruct")
    ||!Equals(WindowHypotheses.RequestOptions(route,analysis.hash,false,false,false,false)["mode"],"ai"))
   throw new Exception("I1 default modes");
  if(!Equals(WindowHypotheses.RequestOptions(route,analysis.hash,false,false,true,false,true)["mode"],WindowHypotheses.ConsolidatedMode))throw new Exception("K3 mode");
  var binding=WindowHypotheses.RequestOptions(route,analysis.hash,false,false,true,true);
  binding["run"]=route.Run;binding["utc"]=route.Utc;binding["i"]=route.Number-1;binding["case"]=route.Case;
  var bound=new WindowAnalysis{mode=WindowHypotheses.ExperimentalMode,hash=analysis.hash,run=route.Run,
   utc=route.Utc,number=route.Number,case_id=route.Case,basis=route.Basis,
   text="HOLD\nTryb: EKSPERYMENTALNY I1 (candidate-only / native Bielik)\nSnapshot SHA256: "+analysis.hash};
  WindowAnalysis.CheckExperimental(binding,bound);
  bound.case_id="incorrect";
  bool rejected=false;try{WindowAnalysis.CheckExperimental(binding,bound);}catch(IOException){rejected=true;}
  if(!rejected)throw new Exception("I1 mismatched response accepted");
  var originalHash=analysis.hash;
  analysis.hash=new string(originalHash[0]=='a'?'b':'a',64);
  try{
   experimentButton.PerformClick();
   var i1wait=Stopwatch.StartNew();
   while(investigationText==null&&i1wait.ElapsedMilliseconds<15000){Application.DoEvents();Thread.Sleep(5);}
   if(investigationText==null||!investigationText.StartsWith("EKSPERYMENT I1 · HOLD")||!investigationText.Contains("snapshot changed"))
    throw new Exception("I1 explicit pipe / stale snapshot gate: "+investigationText);
  }finally{analysis.hash=originalHash;CancelWork();investigationText=null;RenderWork();}
  File.WriteAllText(FileAt("check-i1-operator.txt"),"I1 explicit button / pipe / stale snapshot / HOLD: PASS");
  k3Button=workLinks.Controls.OfType<Button>().Single(b=>b.Text==WindowHypotheses.ConsolidatedLabel);
  analysis.hash=new string(originalHash[0]=='a'?'b':'a',64);
  try{
   k3Button.PerformClick();
   var k3wait=Stopwatch.StartNew();
   while(investigationText==null&&k3wait.ElapsedMilliseconds<15000){Application.DoEvents();Thread.Sleep(5);}
   if(investigationText==null||!investigationText.StartsWith("HOLD")||!investigationText.Contains("snapshot changed"))
    throw new Exception("K3 pipe / stale snapshot: "+investigationText);
  }finally{analysis.hash=originalHash;CancelWork();investigationText=null;RenderWork();}
  File.WriteAllText(FileAt("check-k3-operator.txt"),"K3 explicit button / pipe / stale snapshot / HOLD: PASS");
  SizeAnalysis(true,true);if(!work.Panel1Collapsed)throw new Exception("Analiza • obszar");
  ReturnAnalysis();if(current!=14||route!=null||!work.Panel2Collapsed||activeId!=key||noteInput.Text!="Szkic ŁÓŚ")throw new Exception("Analiza • powrót");
  noteInput.Text=saved;Remember();
  OpenPage(2);var series=(A)data["series"];
  foreach(A row in series.Cast<A>().Take(3))TraceSelection((int)row[0],false);
  WaitForWindow();
  if(analysis.number!=(int)((A)series[2])[0])throw new Exception("Wyścig wyników");
  CloseAnalysis();
 }
}

partial class Tray {
 static string SummaryMs(List<double> values){
  values.Sort();
  return String.Format(System.Globalization.CultureInfo.InvariantCulture,
   "n={0} p50={1:F2} p95={2:F2} p99={3:F2} max={4:F2}",values.Count,
   values[49],values[94],values[98],values.Last());
 }
 void BenchmarkAnalysis(){
  if(!testing||Environment.GetEnvironmentVariable("MOON_CHECK_BENCH")!="1")return;
  if(Path.GetFileName(ReadRun())!="20000102T000000000000Z"||!File.Exists(FileAt("STOP"))||Running())
    throw new Exception("Tylko izolowana historia syntetyczna");
  OpenPage(2);Rows("trace");
  var grid=tables["trace"];var series=((A)snap["series"]).Cast<A>().ToDictionary(r=>(int)r[0]);
  var lines=new List<string>();
  using(var proc=Process.GetCurrentProcess()){
   var procStart=proc.TotalProcessorTime;
   foreach(bool large in new[]{false,true}){
    var rules=Engine.Default();
    if(large)while(rules.Count<50)rules.Add(new Rule("Test "+rules.Count,0,0,rules.Count-1,11));
    var w0=new List<double>();var w0warm=new List<double>();var w1=new List<double>();var w1warm=new List<double>();
    var graph=new List<double>();var ui=new List<double>();var cpu=new List<double>();var sizes=new List<double>();
    var cache=new WindowAnalysisCache();
    for(int k=0;k<100;k++){
     var item=grid.Items[k];int num=int.Parse(item.Text);var row=series[num];
     foreach(var times in new[]{w0,w0warm}){
      var a=Stopwatch.StartNew();InspectSummary(grid,item,"trace");summaryBox.Update();
      if(summaryBox.Text.Length<5)throw new Exception("W0");
      times.Add(a.Elapsed.TotalMilliseconds);Dismiss();
     }
     var target=WindowRoute.From((string)snap["run"],num,(string)row[1],null,2,period.SelectedIndex);
     foreach(var times in new[]{w1,w1warm}){
      var watch=Stopwatch.StartNew();enlarged=true;route=target;
      FitWork();ui.Add(watch.Elapsed.TotalMilliseconds);
      var result=cache.Find(target.Identity);
      if(times==w1){
       if(result!=null)throw new Exception("Stan pamięci");
       var t=Task.Run(async ()=>{await Task.Delay(100);return WindowAnalysis.Read(root,target,rules,new D(),CancellationToken.None);});
       while(!t.IsCompleted){Application.DoEvents();Thread.Sleep(2);}
       result=t.Result;cache.Add(target.Identity,result);cpu.Add(result.workerMs);
       sizes.Add(System.Text.Encoding.UTF8.GetByteCount(result.record));
      }
      var draw=Stopwatch.StartNew();viewMode.SelectedIndex=0;
      PresentWindow(target,result);analysisText.Update();
      if(analysisText.TextLength<5||!route.Matches(analysis))throw new Exception("W1");
      times.Add(watch.Elapsed.TotalMilliseconds);
      viewMode.SelectedIndex=2;BuildTree(false);dependencies.Update();
      if(times==w1)graph.Add(watch.Elapsed.TotalMilliseconds);
      ui.Add(draw.Elapsed.TotalMilliseconds);
      CloseAnalysis();Application.DoEvents();
     }
    }
    lines.Add("nodes="+rules.Count+" W0-first "+SummaryMs(w0)+" W0-repeat "+SummaryMs(w0warm));
    lines.Add("W1-first "+SummaryMs(w1)+" W1-repeat "+SummaryMs(w1warm)+" graph-first "+SummaryMs(graph));
    lines.Add("W1 synchronous max_ms="+ui.Max()+" child_cpu_ms "+SummaryMs(cpu)+" record_bytes "+SummaryMs(sizes));
    proc.Refresh();lines.Add("ws="+proc.WorkingSet64+" peak="+proc.PeakWorkingSet64+" handles="+proc.HandleCount);
   }
   var cancel=new CancellationTokenSource();
   var slow=WindowRoute.From((string)snap["run"],4320,(string)series[4320][1],null,2,period.SelectedIndex);
   var attempt=Task.Run(()=>{try{WindowAnalysis.Read(root,slow,Engine.Default(),new D(),cancel.Token);}
    catch(IOException){}catch(OperationCanceledException){}});
   Thread.Sleep(20);var timer=Stopwatch.StartNew();cancel.Cancel();
   if(!attempt.Wait(1000))throw new Exception("Anulowanie");
   lines.Add("cancel_ms="+timer.ElapsedMilliseconds+" form_cpu_ms="+(proc.TotalProcessorTime-procStart).TotalMilliseconds);
   cancel.Dispose();
  }
  File.WriteAllLines(FileAt("validation/analysis.txt"),lines);
 }
}

// A focusable node and its immediate neighbourhood. The tree keeps the complete edge list.
sealed class WindowGraph : Control {
 readonly List<KeyValuePair<Rectangle,string>> boxes=new List<KeyValuePair<Rectangle,string>>();
 string center;
 string[] inputs=new string[0],outputs=new string[0];
 public Action<string> SelectObject;
 public WindowGraph(){
  DoubleBuffered=true;ResizeRedraw=true;Dock=DockStyle.Top;Visible=false;
  AccessibleName="Graf zależności • komplet połączeń w drzewie";
 }
 public void FocusOn(string id,List<string[]> edges){
  center=id;
  inputs=edges.Where(e=>e[1]==id).Select(e=>e[0]).Distinct().ToArray();
  outputs=edges.Where(e=>e[0]==id).Select(e=>e[1]).Distinct().ToArray();
  AccessibleDescription=String.Join(", ",inputs)+" → "+center+" → "+String.Join(", ",outputs);
  Invalidate();
 }
 protected override void OnMouseClick(MouseEventArgs e){
  base.OnMouseClick(e);
  if(e.Button!=MouseButtons.Left)return;
  foreach(var pair in boxes)if(pair.Key.Contains(e.Location)){SelectObject(pair.Value);return;}
 }
 protected override void OnPaint(PaintEventArgs e){
  var g=e.Graphics;g.Clear(Skin.Paper);boxes.Clear();
  if(String.IsNullOrEmpty(center)||Width<120)return;
  int width=(Width-72)/3, h=Font.Height+9, mid=Height/2;
  var main=new Rectangle((Width-width)/2,mid-h/2,width,h);
  using(var pen=new Pen(Skin.Accent,1.5f)){
   pen.EndCap=System.Drawing.Drawing2D.LineCap.ArrowAnchor;
   for(int side=0;side<2;side++){
    var items=side==0?inputs:outputs;
    int rows=Math.Min(items.Length,Math.Max(1,(Height-5)/(h+3)));
    for(int j=0;j<rows;j++){
     int y=(Height-rows*(h+3))/2+j*(h+3);
     var r=new Rectangle(side==0?1:Width-width-1,y,width,h);
     if(side==0)g.DrawLine(pen,r.Right,y+h/2,main.Left,mid);
     else g.DrawLine(pen,main.Right,mid,r.Left,y+h/2);
     if(j==rows-1&&items.Length>rows)PaintLabel(g,r,"+"+(items.Length-j)+" w drzewie",false,false);
     else PaintLabel(g,r,items[j],false,true);
    }
   }
  }
  PaintLabel(g,main,center,true,true);
 }
 void PaintLabel(Graphics g,Rectangle bounds,string label,bool active,bool link){
  using(var b=new SolidBrush(active?Skin.Selected:Skin.Card))g.FillRectangle(b,bounds);
  TextRenderer.DrawText(g,label,Font,bounds,active?Skin.Accent:Skin.Ink,
    TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPrefix|TextFormatFlags.EndEllipsis);
  if(link)boxes.Add(new KeyValuePair<Rectangle,string>(bounds,label));
 }
}
