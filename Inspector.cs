using System;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Windows.Forms;
using System.Collections.Generic;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;

partial class Studio {
 public ListView[] Inspectors(){return new[]{history,proof,changes,liveList};}
 public string ActiveSource(){return source.Text;}
 public bool ShowFeed(string key){
  var hits=liveList.Items.Cast<ListViewItem>().Where(i=>{
   string n=((Feed)i.Tag).Name;
   return n==key||Short(n)==key||n.Replace("Microsoft-Windows-","")==key;
  }).ToArray();
  if(hits.Length!=1)return false;
  hits[0].Selected=true;hits[0].EnsureVisible();liveList.Focus();return true;
 }
}
partial class Care {
 public ListView[] Inspectors(){return new[]{stats,events,feeds,app,periods,timings};}
}
partial class Tray {
 Panel drawer=new Panel{Dock=DockStyle.Right,Width=338,Visible=false,Padding=new Padding(12),BackColor=card};
 TextBox summaryBox=Box();
 Label drawerTitle;
 FlowLayoutPanel links;
 ListView ownerList;
 int linkCount;
 void Dismiss(){
  drawer.Visible=false;
  if(ownerList!=null&&ownerList.Visible)ownerList.Focus();
 }
 void Route(string name,Action fn){
  ButtonFor(links,name,fn);linkCount++;
 }
 void ToPage(string name,int index){Route(name,()=>OpenPage(index));}
 void ShowSample(int id){
  if(!snap.ContainsKey("details")||!((D)snap["details"]).ContainsKey(id.ToString())){
   Say("Okno "+id+" poza zakresem. Poszerz zakres i odśwież.");return;
  }
  FocusRow(id);
 }
 void SourceRoute(string key){
  Route("Pokaż źródło",()=>{OpenPage(9);if(!studio.ShowFeed(key))Say("Nie znaleziono jednoznacznego źródła. Sprawdź listę kanałów.");});
 }
 void Inspect(ListView list,ListViewItem item,string key){
  if(item==null)return;
  if(key=="trace"){TraceSelection(int.Parse(item.Text),false);return;}
  InspectSummary(list,item,key);
 }
 void InspectSummary(ListView list,ListViewItem item,string key){
  ownerList=list;
  while(links.Controls.Count>0)links.Controls[0].Dispose();
  linkCount=0;
  string[] cells=item.SubItems.Cast<ListViewItem.ListViewSubItem>().Select(c=>c.Text).ToArray();
  var info=new StringBuilder();string caption=key,help="";
  int column=-1,id;
  switch(key){
   case "acts":caption="Decyzja agenta";column=0;
    help=cells.Length>5&&cells[5].StartsWith("nieustalona")?"Do kontroli • brak historycznej wersji zasad.": "ALLOW dotyczy tylko wpisu aplikacji. Porównaj propozycję z odczytem i wersją zasad.";ToPage("Historia zasad",7);break;
   case "models":caption="Wyniki modelu";help="Trafność oznacza zgodność z regułą. Sprawdź osobno luki oraz czasy odpowiedzi.";
    Route("Ewolucja",()=>{OpenPage(13);care.Go(5);});ToPage("Oceny okien",2);break;
   case "patterns":caption="Grupa zdarzeń";column=4;
    help="Liczba zdarzeń może przekraczać liczbę okien. Przejdź do ostatniego wystąpienia.";break;
   case "inv":caption="Niezmiennik";help="Brak potwierdzenia może wynikać z braku danych. Porównaj kanały i odpowiedzi modeli.";
    ToPage("Kanały",8);ToPage("Oceny okien",2);ToPage("Mapa modelu",10);break;
   case "logs":caption="Wersja zasad";help="Zakres historyczny. Otwarcie nie zmienia bieżących zasad.";
    int mask;if(cells.Length>4&&int.TryParse(cells[4],out mask))for(int j=0;j<bits.Length;j++)info.AppendLine(((mask&(1<<j))!=0?"TAK   ":"NIE   ")+bits[j].Text);
    ToPage("Zakres działań",6);ToPage("Agenci AI",3);break;
   case "channel":caption="Kanał • "+studio.ActiveSource();column=0;help="Pełny odczyt z zerem zdarzeń różni się od braku dostępu.";break;
   case "proof":info.AppendLine(item.ToolTipText);caption="Porównanie";column=0;help="Wynik symulacji na zapisanych danych. Historyczna decyzja pozostaje bez zmian.";break;
   case "pace":caption="Zmiana tempa";if(cells.Length>2)SourceRoute(cells[2]);break;
   case "feed":caption="Czujnik";var f=item.Tag as Feed;
    if(f!=null)info.AppendLine(f.Name).AppendLine(f.Ids);
    help="Zmiany ustawień wymagają przycisku Zastosuj.";Route("Wróć do ustawień",Dismiss);break;
   case "health":caption="Jakość odczytu";help="Porównaj ostatnie 20 ocen z całą próbą.";
    Route("Dziennik pomiarów",()=>{Dismiss();care.Go(1);});ToPage("Kanały",8);break;
   case "event":caption="Pomiar diagnostyczny";column=1;break;
   case "feeds":caption="Adaptacja źródła";SourceRoute(cells[0]);break;
   case "app":caption="Operacja aplikacji";help="Czas wykonania i kod dotyczą operacji aplikacji.";ToPage("Podręcznik",16);break;
   case "periods":caption="Jakość w okresie";help="Zgodność obu modeli przy luce nie potwierdza pełnego odczytu.";ToPage("Niezmienniki",4);break;
   case "timings":caption="Czas i zgodność";help="Percentyle obejmują odpowiedzi z pomiarem czasu. Braki nie są zerami.";ToPage("Agenci AI",3);break;
   case "trace":caption="Ocena okna";column=0;break;
   case "windows":caption="Zdarzenie Windows";info.AppendLine(details.Text);ToPage("Kanały",8);break;
  }
  if((key=="periods"||key=="timings")&&cells.Length>0){
   var segment=System.Text.RegularExpressions.Regex.Match(cells[0],@"^#(\d+)–(\d+)");
   if(segment.Success){
    int first=int.Parse(segment.Groups[1].Value),last=int.Parse(segment.Groups[2].Value);
    Route("Pierwsze okno",()=>ShowSample(first));if(last!=first)Route("Ostatnie okno",()=>ShowSample(last));
   }
  }
  if(column>=0&&column<cells.Length&&int.TryParse(cells[column],out id)){
   caption+="  #"+id;
   if(key!="trace")Route("Pokaż okno",()=>ShowSample(id));
   Route("Mapa okna",()=>studio.Locate(id.ToString()));
   if(batch!=null&&AllCases(batch).Any(x=>x.number==id))Route("Alerty okna",()=>CaseFor(id));
   else info.AppendLine("Brak powiązanego alertu w odczytanym zakresie.");
   if(snap.ContainsKey("details")&&((D)snap["details"]).ContainsKey(id.ToString()))
    info.AppendLine().AppendLine("DANE OKNA").AppendLine((string)((D)snap["details"])[id.ToString()]);
  }
  var body=new StringBuilder();
  for(int j=0;j<cells.Length&&j<list.Columns.Count;j++)body.AppendLine(list.Columns[j].Text+"    "+(cells[j].Length>0?cells[j]:"—"));
  drawerTitle.Text=caption;
  summaryBox.Text=body.AppendLine().AppendLine(help).AppendLine().Append(info).ToString();
  summaryBox.Select(0,0);summaryBox.ScrollToCaret();
  drawer.Width=main.Parent.ClientSize.Width<890?main.Parent.ClientSize.Width:Math.Max(320,Math.Min(420,main.Parent.ClientSize.Width/3));
  drawer.Visible=true;
 }
 void BindList(ListView list,string key){
  list.MultiSelect=false;list.Cursor=Cursors.Hand;list.AccessibleDescription="Kliknij wiersz lub naciśnij Enter, aby zobaczyć szczegóły.";
  list.MouseClick+=(s,e)=>{if(e.Button==MouseButtons.Left)Inspect(list,list.GetItemAt(e.X,e.Y),key);};
  list.KeyUp+=(s,e)=>{
   if((e.KeyCode==Keys.Enter||e.KeyCode==Keys.Up||e.KeyCode==Keys.Down||e.KeyCode==Keys.Home||e.KeyCode==Keys.End)&&list.SelectedItems.Count==1)
    Inspect(list,list.SelectedItems[0],key);
  };
  list.VisibleChanged+=(s,e)=>{if(ownerList==list&&!list.Visible)drawer.Visible=false;};
 }
 void BindInspector(){
  BuildAnalysis();
  drawer.Controls.Add(summaryBox);
  links=Tools(110);links.Dock=DockStyle.Bottom;drawer.Controls.Add(links);
  drawerTitle=Line("",38,aqua,12);drawer.Controls.Add(drawerTitle);
  var top=Tools(44);ButtonFor(top,"Zamknij  Esc",Dismiss);drawer.Controls.Add(top);
  drawer.Controls.Add(Line("SZCZEGÓŁY   /   chwila wyboru",28,gold));
  foreach(var pair in tables)if(pair.Key!="alarms")BindList(pair.Value,pair.Key);
  var keys=new[]{"channel","proof","pace","feed","health","event","feeds","app","periods","timings"};
  int k=0;foreach(var list in studio.Inspectors().Concat(care.Inspectors()))BindList(list,keys[k++]);
  alerts.Cursor=Cursors.Hand;

 }
}
partial class Tray {
 void CheckInspector(D data){
  snap=data;
  foreach(string key in new[]{"acts","models","patterns","inv","logs","trace"}){
   OpenPage(key=="acts"||key=="models"?3:key=="logs"?7:key=="trace"?2:4);
   Rows(key);
   ListView list=tables[key];
   if(list.Items.Count==0)continue;
   var item=list.Items[0];item.Selected=true;item.EnsureVisible();PerformLayout();
   var mouse=typeof(Control).GetMethod("OnMouseClick",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
   mouse.Invoke(list,new object[]{new MouseEventArgs(MouseButtons.Left,1,6,item.Bounds.Top+4,0)});
   if(key=="trace")CheckSelectedWindow(item);
   else{
    if(!drawer.Visible||summaryBox.Text.Length<5||linkCount==0||ownerList!=list)throw new Exception("Mouse "+key);
    Dismiss();
   }
   var keyboard=typeof(Control).GetMethod("OnKeyUp",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance);
   keyboard.Invoke(list,new object[]{new KeyEventArgs(Keys.Enter)});
   if(key=="trace")CheckSelectedWindow(item);
   else{
    if(!drawer.Visible||ownerList!=list)throw new Exception("Keyboard "+key);
    Dismiss();
   }
  }
  int j=0;
  foreach(var list in studio.Inspectors().Concat(care.Inspectors())){
   OpenPage(j==0?8:j==1?12:j<4?9:13);
   if(j>=4)care.TestTab(new[]{0,1,2,3,5,5}[j-4]);
   j++;
   if(list.Items.Count==0)continue;
   list.Items[0].Selected=true;
   typeof(Control).GetMethod("OnKeyUp",System.Reflection.BindingFlags.NonPublic|System.Reflection.BindingFlags.Instance).Invoke(list,new object[]{new KeyEventArgs(Keys.Enter)});
   if(!drawer.Visible||ownerList!=list||summaryBox.Text.Length==0)throw new Exception("Inspector "+j);
   Dismiss();
  }
  OpenPage(0);
 }
}
partial class Care { public void TestTab(int n){tabs.SelectedIndex=n;} }
