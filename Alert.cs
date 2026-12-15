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
 public int number{get;set;} public int rank{get;set;} public string key{get;set;} public string time{get;set;} public string title{get;set;} public string details{get;set;} public string step{get;set;}
 public string Clock(){return DateTime.Parse(time).ToLocalTime().ToString("dd.MM HH:mm:ss");}
 public string Level(){return rank==3?"PILNE":rank==2?"DO SPRAWDZENIA":"OBSERWACJA";}
}
class Batch {public int training{get;set;} public int last{get;set;} public string time{get;set;} public List<Signal> items{get;set;}}
class Notice:Panel {
 public Label tag,title,info;public Button detail,demo;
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
  detail=ActionButton("Historia alertów");demo=ActionButton("Symuluj alert AI");
  foreach(var b in new[]{detail,demo}){b.Location=new Point(Width-182,b==detail?15:56);b.Anchor=AnchorStyles.Top|AnchorStyles.Right;Controls.Add(b);}
  Set(amber,"ODCZYT","Wczytuję zdarzenia…","Trwa sprawdzanie lokalnego raportu.");
 }
 public void Set(Color c,string label,string main,string evidence){stripe.BackColor=tag.ForeColor=c;tag.Text=label;title.Text=main;info.Text=evidence;}
}
partial class Tray {
 Notice notice;Batch batch;bool checking;int newest=-1;
 static string AlertPath(string name){return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,name);}
 static Batch ReadBatch(int limit){
  using(var sha=SHA256.Create())if(BitConverter.ToString(sha.ComputeHash(File.ReadAllBytes(AlertPath("alarm7.py")))).Replace("-","")!="8D2A8F135F0057689D6F068C8DCCD1249A7549C63157DB252E781D00FA851218")throw new IOException();
  string python=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Python\Python312\python.exe");
  using(var p=Process.Start(new ProcessStartInfo(python,"-I -S -B alarm7.py "+limit){CreateNoWindow=true,UseShellExecute=false,WorkingDirectory=AppDomain.CurrentDomain.BaseDirectory,RedirectStandardOutput=true})){
   var read=p.StandardOutput.ReadToEndAsync();if(!p.WaitForExit(20000)||p.ExitCode!=0)throw new IOException();
   return new JavaScriptSerializer{MaxJsonLength=32000000}.Deserialize<Batch>(read.Result);
  }
 }
 static bool Stale(Batch b){double s=(DateTime.UtcNow-DateTime.Parse(b.time).ToUniversalTime()).TotalSeconds;return s>125||s< -5||!Running();}
 static void PaintNotice(Notice n,Batch b){
  n.detail.Text="Historia alertów  ("+b.items.Count+")";
  if(Stale(b)){n.Set(Notice.amber,"BRAK BIEŻĄCEGO ODCZYTU","Dane historyczne","Sprawdź pracę monitora. Ostatnie okno "+b.last);return;}
  var s=b.items.FirstOrDefault(x=>x.number==b.last)??b.items.FirstOrDefault(x=>x.rank>=2);
  if(s==null){n.Set(Notice.mint,"MOON    /    OKNO "+b.last+"    /    BAZA ZACHOWAŃ "+b.training+" Z 20","Brak nowych wskazań w tym oknie","Reguły dotyczą obserwowanych zdarzeń. Sprawca i użycie AI pozostają nieustalone.");return;}
  n.Set(s.rank==3?Notice.red:Notice.amber,(s.number==b.last?"BIEŻĄCE":"HISTORYCZNE")+"    /    "+s.Level()+"    /    "+s.Clock()+"    /    OKNO "+s.number,s.title,s.details);
 }
 async void RefreshNotices(){
  if(checking)return;checking=true;
  try{int limit=new[]{15,60,120,360,1440,4320}[Math.Max(0,period.SelectedIndex)];
   Batch b=await Task.Run(()=>ReadBatch(limit));if(IsDisposed)return;batch=b;PaintNotice(notice,b);if(current==14)DisplayAlerts();
   var s=b.items.FirstOrDefault(x=>x.rank>=2&&x.number>newest&&x.number==b.last);
   if(s!=null&&!Stale(b))Say(s.Level()+" • "+s.title+" • okno "+s.number);
   newest=b.last;
  }catch{Journal.Log("Alerty","Odczyt","BŁĄD");batch=null;if(current==14)DisplayAlerts();notice.Set(Notice.amber,"LUKA OBSERWACJI","Nie udało się odczytać alertów","Sprawdź stan monitora i źródła danych.");}finally{checking=false;}
 }
 void InstallNotice(){
  notice=new Notice{Dock=DockStyle.Top};pages[0].Controls.Add(notice);
  notice.demo.Click+=(s,e)=>OpenPage(15);
  notice.detail.Click+=(s,e)=>OpenPage(14);
  period.SelectedIndexChanged+=(s,e)=>RefreshNotices();
 }
 void BuildDemo(){
  var f=pages[15];f.AutoScroll=true;
  var top=new Notice();top.Bounds=new Rectangle(16,16,928,105);top.Set(Notice.red,"SYMULACJA    /    P1    /    PRZYKŁAD FIKCYJNY","Podejrzenie działania wrogiego agenta AI","W rejestrze pojawił się wpis pomimo decyzji HOLD. Autorstwo i intencja wymagają potwierdzenia.");
  top.detail.Visible=false;top.demo.Visible=false;foreach(var l in new[]{top.tag,top.title,top.info})l.Width=890;f.Controls.Add(top);
  string[] names={"DECYZJA","EFEKT","METANIEZMIENNIK"};
  string[] values={"HOLD","Wpis istnieje","Naruszony"};
  string[] sub={"Zapis wstrzymany","Odczyt kontrolny rejestru","HOLD wymaga braku wpisu"};
  for(int j=0;j<3;j++){
   var p=new Panel{Bounds=new Rectangle(16+312*j,133,304,108),BackColor=Color.FromArgb(22,39,57)};f.Controls.Add(p);
   var a=Notice.TextLine(names[j],9,true);a.ForeColor=Color.LightSteelBlue;a.SetBounds(16,8,274,24);p.Controls.Add(a);
   var b=Notice.TextLine(values[j],16,true);b.ForeColor=j==0?Notice.amber:Notice.red;b.SetBounds(16,32,280,38);p.Controls.Add(b);
   var c=Notice.TextLine(sub[j],10,false);c.SetBounds(16,70,278,27);p.Controls.Add(c);
  }
  var header=Notice.TextLine("CO SPRAWDZIĆ",10,true);header.ForeColor=Notice.mint;header.SetBounds(22,254,800,26);f.Controls.Add(header);
  var body=Notice.TextLine("1. Porównaj decyzję, wersję zasad i potwierdzenie zapisu w tym samym oknie.\r\n2. Sprawdź, który proces wykonał zapis i czy mógł to być błąd aplikacji.\r\n3. Przed przypisaniem działania AI potwierdź tożsamość wykonawcy w niezależnym źródle.",11,false);body.SetBounds(22,282,910,88);f.Controls.Add(body);
  var foot=Notice.TextLine("DEMO   •   Bez zapisu do historii i bez zmian w Windows.",10,true);foot.SetBounds(22,388,700,45);foot.ForeColor=Notice.amber;f.Controls.Add(foot);
  var close=Notice.ActionButton("Zamknij symulację");close.Location=new Point(776,394);close.Click+=(s,e)=>OpenPage(0);f.Controls.Add(close);
 }
 ListView alerts;
 TextBox evidence;
 Signal chosen;
 Label alertInfo;
 void BuildAlerts(){
  var page=pages[14];
  alerts=Grid("alarms","Czas lokalny/150|Okno/70|Priorytet/180|Sygnał/530");
  page.Controls.Add(alerts);
  evidence=Box();evidence.Dock=DockStyle.Bottom;evidence.Height=145;page.Controls.Add(evidence);
  alertInfo=Line("Trwa odczyt…",38,aqua);page.Controls.Add(alertInfo);
  var tools=Tools(48);page.Controls.Add(tools);
  ButtonFor(tools,"Pokaż okno",()=>{if(chosen!=null)FocusRow(chosen.number);});
  ButtonFor(tools,"Mapa okna",()=>{if(chosen!=null)studio.Locate(chosen.number.ToString());});
  ButtonFor(tools,"Mitygacje",Advice);ButtonFor(tools,"Symuluj alert AI",()=>OpenPage(15));
  ButtonFor(tools,"Odśwież",RefreshNotices);
  alerts.SelectedIndexChanged+=(s,e)=>{
   if(alerts.SelectedItems.Count==0)return;
   chosen=(Signal)alerts.SelectedItems[0].Tag;
   evidence.Text=chosen.details+"\r\n\r\n"+chosen.step+"\r\n\r\nDane z okna nie potwierdzają udziału AI.";
  };
 }
 void DisplayAlerts(){
  var prev=chosen;chosen=null;alerts.BeginUpdate();alerts.Items.Clear();
  evidence.Text=batch==null?"Nie ma aktualnego odczytu.":"Brak wskazań w tym zakresie.";
  alertInfo.Text=batch==null?"Luka obserwacji":(Stale(batch)?"Dane historyczne":"Ostatnie okno "+batch.last)+"    •    Baza zachowań "+batch.training+" / 20    •    Wskazania "+batch.items.Count;
  if(batch!=null)foreach(var x in batch.items){
   var item=new ListViewItem(new[]{x.Clock(),x.number.ToString(),x.Level(),x.title}){Tag=x,ForeColor=x.rank==3?Notice.red:x.rank==2?Notice.amber:Color.LightSteelBlue};
   alerts.Items.Add(item);
   if(prev!=null&&prev.key==x.key&&prev.number==x.number)item.Selected=true;
  }
  alerts.EndUpdate();
  if(alerts.Items.Count>0&&alerts.SelectedItems.Count==0)alerts.Items[0].Selected=true;
  if(alerts.SelectedItems.Count>0)alerts.SelectedItems[0].EnsureVisible();
 }
}
