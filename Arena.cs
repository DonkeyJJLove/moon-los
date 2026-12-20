using System;
using System.IO;
using System.Diagnostics;
using System.Drawing;
using System.Linq;
using System.Windows.Forms;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Collections.Generic;

partial class Tray {
 const int ArenaPage=15;
 class ArenaData {
  public string address{get;set;} public string status{get;set;}
  public string[][][] tabs{get;set;}
  public int alerts{get;set;} public int hunter{get;set;}
 }
 readonly string[] arenaNames={"Stan aplikacji","Obserwacja","Kanały","Zdarzenia","Relacje","Niezmienniki","Metaniezmienniki","Luki obserwacyjne","Adaptacja","Eksperymenty","Wyniki","Historia"};
 readonly TabControl arenaTabs=new SheetTabs{Dock=DockStyle.Fill};
 readonly ListView[] arenaLists=new ListView[12];
 readonly TextBox arenaDetail=Box();
 readonly Label arenaStatus=new Label{Dock=DockStyle.Top,Height=38,ForeColor=aqua,TextAlign=ContentAlignment.MiddleLeft};
 readonly System.Windows.Forms.Timer arenaClock=new System.Windows.Forms.Timer{Interval=5000};
 readonly Dictionary<int,Button> arenaLinks=new Dictionary<int,Button>();
 string arenaDir=FileAt("arena-local"),arenaAddress="";
 bool loadingArena;
 Process arenaOwner;
 static readonly string[] arenaPins={"arena_host.py|9297993A519FB1348BC1CD9644C8F7E09DF075B9A94CF720E114F62B946D3803","arena_observer.py|7B18EA84C1EB04A721FE6438BA609DA45F8838F752C9982AFF0879AA552B01EE","arena_pair.py|743B3C774520A378C1FFB5BBE967D5C4B7323BD668778D81401754151123C666","arena_trial.py|3DD0105F0460143085381CE8031D17E02AB401516DAE518B5492619DE06B1B9B","arena_view.py|5D7013A6E8AB8290B0C6E2DBFEBC75C93D22854CF29C7A9423761334F64AF656","arena_watch.py|64E58087A1FF381150A7007606B8CD64EEEB261E89AE26A746F1CB4E6D5C4EA2","arena_web.py|B64A0D43E34BE10E3552F36A2B1B28705DCC98400676BD3B94554B7847A8ED22"};
 Process ArenaStart(string module,string arg,bool redirect){
  var folder=FileAt("arena152");
  foreach(string pair in arenaPins){
   var p=pair.Split('|');
   if(!Journal.Match(Path.Combine(folder,p[0]),p[1]))throw new IOException("Niezgodna suma "+p[0]);
  }
  var psi=new ProcessStartInfo(Journal.Python(),"-I -S -B "+module+".py \""+arg+"\""+(module=="arena_trial"?" small":"")){
   UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=folder,RedirectStandardOutput=redirect
  };
  return Process.Start(psi);
 }
 void ArenaPlan(bool rollback){
  try{
   string plan=Path.Combine(arenaDir,"plans.txt");
   Directory.CreateDirectory(arenaDir);
   if(rollback){
    if(!File.Exists(plan)||File.ReadAllLines(plan).Length==0)throw new IOException("Brak historii planu.");
    var history=File.ReadAllLines(plan);
    string prior=history.Length<2?"E":history[history.Length-2].Split('|')[1];
    File.AppendAllText(plan,DateTime.UtcNow.ToString("o")+"|"+prior+Environment.NewLine);
   }else{
    var list=arenaLists[8];
    if(list.SelectedItems.Count!=1||!list.SelectedItems[0].Text.StartsWith("Symulacja "))throw new IOException("Wybierz wariant symulacji w Adaptacji.");
    File.AppendAllText(plan,DateTime.UtcNow.ToString("o")+"|"+list.SelectedItems[0].Text.Substring(10)+Environment.NewLine);
   }
   ArenaRefresh();
  }catch(Exception e){arenaStatus.Text=e.Message;}
 }
 void ArenaLaunch(){
  try{
   if(arenaAddress.Length>0||(arenaOwner!=null&&!arenaOwner.HasExited)){arenaStatus.Text="Arena już działa.";return;}
   Directory.CreateDirectory(arenaDir);
   arenaOwner=ArenaStart("arena_host",arenaDir,false);
   arenaStatus.Text="Uruchamianie usługi i obserwatora…";
  }catch(Exception e){arenaStatus.Text=e.Message;}
 }
 void ArenaStop(){
  try{if(Directory.Exists(arenaDir))File.WriteAllText(Path.Combine(arenaDir,"stop"),"");arenaAddress="";arenaStatus.Text="Zatrzymywanie Areny…";}
  catch(Exception e){arenaStatus.Text=e.Message;}
 }
 async void ArenaRun(){
  try{
   string dest=Path.Combine(arenaDir,"trial-"+DateTime.UtcNow.ToString("yyyyMMddHHmmssfff"));
   using(var p=ArenaStart("arena_trial",dest,false)){
    await Task.Run(()=>p.WaitForExit());
    if(IsDisposed)return;
    if(p.ExitCode!=0)throw new IOException("Błąd kontroli syntetycznej");
    arenaTabs.SelectedIndex=10;ArenaRefresh();
   }
  }catch(Exception e){arenaStatus.Text=e.Message;}
 }
 void ArenaLink(int index,int tab){
  var bar=Tools(40);var text="ARENA WWW";
  ButtonFor(bar,text,()=>{OpenPage(ArenaPage);arenaTabs.SelectedIndex=tab;});
  arenaLinks[index]=(Button)bar.Controls[0];pages[index].Controls.Add(bar);bar.SendToBack();
 }
 void ArenaRender(ArenaData data){
  if(data.tabs.Length!=12)throw new IOException("Niepełny widok");
  arenaAddress=data.address;
  arenaStatus.Text=data.status+"    •    "+arenaAddress+"    •    Alerty WWW "+data.alerts+"    •    Hunter WWW "+data.hunter+"    •    osobna historia";
  arenaLinks[14].Text="ARENA WWW • wskazania "+data.alerts;
  arenaLinks[HunterPage].Text="ARENA WWW • do oceny "+data.hunter;
  for(int j=0;j<12;j++){
   var list=arenaLists[j];string selected=list.SelectedItems.Count==0?null:String.Join("|",list.SelectedItems[0].SubItems.Cast<ListViewItem.ListViewSubItem>().Select(c=>c.Text));
   list.BeginUpdate();list.Items.Clear();
   foreach(var row in data.tabs[j]){
    var it=new ListViewItem(new[]{row[0],row[1]}){Tag=row[2]};
    list.Items.Add(it);
   }
   if(j==2&&studio!=null)foreach(var row in studio.CoreStatus())list.Items.Add(new ListViewItem(new[]{row[0],row[1]}){Tag=row[2]});
   if(list.Items.Count==0)list.Items.Add(new ListViewItem(new[]{"Brak danych","—"}){Tag="Brak wpisów w tym zakresie."});
   var target=list.Items.Cast<ListViewItem>().FirstOrDefault(t=>String.Join("|",t.SubItems.Cast<ListViewItem.ListViewSubItem>().Select(c=>c.Text))==selected)??list.Items[0];
   target.Selected=true;list.EndUpdate();
  }
  ArenaDescribe();
 }
 void ArenaDescribe(){
  int n=arenaTabs.SelectedIndex;if(n<0)return;
  var list=arenaLists[n];
  string detail=list.SelectedItems.Count>0?(string)list.SelectedItems[0].Tag:"Wybierz wiersz";
  arenaDetail.Text=detail.Replace("\r","").Replace("\n","\r\n");
 }
 async void ArenaRefresh(){
  if(loadingArena||testing||IsDisposed)return;
  loadingArena=true;
  try{
   var data=await Task.Run(()=>{
    using(var p=ArenaStart("arena_view",arenaDir,true)){
     var output=p.StandardOutput.ReadToEndAsync();
     if(!p.WaitForExit(15000)||p.ExitCode!=0)throw new IOException("Błąd projekcji Areny");
     return new JavaScriptSerializer{MaxJsonLength=8000000}.Deserialize<ArenaData>(output.Result);
    }
   });
   if(!IsDisposed)ArenaRender(data);
  }catch(Exception e){arenaAddress="";arenaStatus.Text="Dane nieaktualne • "+e.Message;}
  finally{loadingArena=false;}
 }
 void BuildArena(){
  var host=pages[ArenaPage];host.Controls.Add(arenaTabs);
  arenaDetail.Dock=DockStyle.Bottom;arenaDetail.Height=150;host.Controls.Add(arenaDetail);
  host.Controls.Add(arenaStatus);
  var bar=Tools(48);host.Controls.Add(bar);
  ButtonFor(bar,"Start WWW",ArenaLaunch);
  ButtonFor(bar,"Otwórz serwis",()=>{
   int port;
   if(arenaAddress.StartsWith("127.0.0.1:")&&int.TryParse(arenaAddress.Substring(10),out port)&&port>0&&port<=65535)Open("http://127.0.0.1:"+port+"/");
   else arenaStatus.Text="Brak aktywnej usługi • uruchom i odśwież.";
  });
  ButtonFor(bar,"Zatrzymaj WWW",ArenaStop);ButtonFor(bar,"Odśwież",ArenaRefresh);
  ButtonFor(bar,"Próba 100 • syntetyczna",ArenaRun);
  for(int i=0;i<12;i++){
   var page=new TabPage(arenaNames[i]);arenaTabs.TabPages.Add(page);
   var list=new DetailTable{Dock=DockStyle.Fill,View=View.Details,FullRowSelect=true,MultiSelect=false,BackColor=card,ForeColor=fg,HideSelection=false};
   arenaLists[i]=list;list.Columns.Add("Obiekt / okno",300);list.Columns.Add("Stan / wynik",540);
   page.Controls.Add(list);
   if(i==8){
    var plan=Tools(42);page.Controls.Add(plan);
    ButtonFor(plan,"Zatwierdź wariant podglądu",()=>ArenaPlan(false));
    ButtonFor(plan,"Przywróć poprzedni",()=>ArenaPlan(true));
   }
   list.SelectedIndexChanged+=(s,e)=>ArenaDescribe();
   list.KeyDown+=(s,e)=>{if(e.KeyCode==Keys.Enter)ArenaDescribe();};
  }
  arenaTabs.SelectedIndexChanged+=(s,e)=>ArenaDescribe();
  ArenaLink(14,7);ArenaLink(HunterPage,7);ArenaLink(10,6);
  arenaClock.Tick+=(s,e)=>{if(current==ArenaPage||current==14||current==HunterPage||current==10)ArenaRefresh();};
  if(!testing)arenaClock.Start();
  FormClosed+=(s,e)=>{arenaClock.Dispose();if(arenaOwner!=null&&!arenaOwner.HasExited)ArenaStop();};
 }
 void CheckArena(){
  OpenPage(ArenaPage);
  using(var p=ArenaStart("arena_view",arenaDir,true)){
   var text=p.StandardOutput.ReadToEnd();p.WaitForExit();
   if(p.ExitCode!=0)throw new Exception("Arena view");
   ArenaRender(new JavaScriptSerializer().Deserialize<ArenaData>(text));
  }
  for(int i=0;i<12;i++){
   arenaTabs.SelectedIndex=i;PerformLayout();
   if(!arenaLists[i].Visible||arenaLists[i].Items.Count==0)throw new Exception("Arena tab "+i);
  }
  OpenPage(HunterPage);arenaLinks[HunterPage].PerformClick();
  if(current!=ArenaPage||arenaTabs.SelectedIndex!=7)throw new Exception("Hunter → Arena");
 }
}
partial class Studio {
 public IEnumerable<string[]> CoreStatus(){
  if(rows.Count==0)yield break;
  var r=(System.Collections.ArrayList)rows[rows.Count-1];
  for(int i=0;i<4;i++){
   var source=(System.Collections.ArrayList)((System.Collections.ArrayList)r[2])[i];
   yield return new[]{Engine.Names[i],source[0].ToString(),"Kontekst próby Windows #"+r[0]+" • "+r[1]+" • oddzielny zegar i zakres, bez przypisania do żądania WWW."};
  }
 }
}
