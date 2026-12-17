using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;
using System.Threading.Tasks;
using System.Security.Cryptography;
using System.Management;
using System.Text;
using System.Linq;
using System.Web.Script.Serialization;
using D=System.Collections.Generic.Dictionary<string,object>;
using A=System.Collections.ArrayList;

partial class Tray {
 static string readerPath=@"C:\Program Files\MOON-LOS\SecurityCounts.exe";
 EventWaitHandle cancel;
 Process helper;
 bool requesting,verifying;
 int fails;
 Label access;
 const string stopPrefix=@"Local\LosStop";
 static bool MonitorArguments(string command,string py){
  foreach(var args in new[]{" -I -S -B monitor3.py --hours 72"," -I -S -B monitor3.py --continuous"})
   foreach(var file in new[]{py,"\""+py+"\""})
    foreach(var tail in new[]{""," --resume"})
     if(string.Equals(command,file+args+tail,StringComparison.OrdinalIgnoreCase))return true;
  return false;
 }
 static string MonitorId(){
  string py=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),@"Programs\Python\Python312\pythonw.exe");
  string owner=null;
  using(var search=new ManagementObjectSearcher("SELECT ProcessId,SessionId,CommandLine,ExecutablePath FROM Win32_Process WHERE Name='pythonw.exe'"))
  using(var rows=search.Get()){
   foreach(ManagementObject row in rows)using(row){
    if(Convert.ToInt32(row["SessionId"])!=Process.GetCurrentProcess().SessionId||!String.Equals((string)row["ExecutablePath"],py,StringComparison.OrdinalIgnoreCase))continue;
    var cmd=((string)row["CommandLine"]??"").Trim();
    if(!MonitorArguments(cmd,py))continue;
    if(owner!=null)throw new IOException("Multiple monitors");
    using(var p=Process.GetProcessById(Convert.ToInt32(row["ProcessId"]))){
     using(var hash=SHA256.Create()){
      string key="LOS9/"+p.Id+"/"+p.StartTime.ToUniversalTime().Ticks+"/"+ReadRun();
      owner=p.Id+" "+BitConverter.ToString(hash.ComputeHash(Encoding.UTF8.GetBytes(key))).Replace("-","").Substring(0,32).ToLowerInvariant();
     }
    }
   }
  }
  if(owner==null||!Running())throw new IOException("Monitor unavailable");
  return owner;
 }
 static bool Trusted(){
  using(var sha=SHA256.Create())using(var file=File.OpenRead(readerPath))
   return BitConverter.ToString(sha.ComputeHash(file)).Replace("-","")==ReaderPin.Sha256;
 }
 void Detach(){
  if(cancel!=null){cancel.Dispose();cancel=null;}
  if(helper!=null){helper.Dispose();helper=null;}
  fails=0;
 }
 void Revoke(){
  if(cancel!=null){cancel.Set();Journal.Log("Security","Zakończenie odczytu");}
  Detach();access.Text="Security   /   Zgoda wyłączona.";access.ForeColor=gold;
 }
 static bool Ready(){
  if(!Trusted())return false;
  using(var p=Process.Start(new ProcessStartInfo(readerPath,"read -2"){WorkingDirectory=Path.GetDirectoryName(readerPath),UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true})){
   return p.WaitForExit(3000)&&p.ExitCode==0&&p.StandardOutput.ReadLine()=="READY";
  }
 }
 static EventWaitHandle Attach(string owner){
  try{return EventWaitHandle.OpenExisting(stopPrefix+owner.Split(' ')[1]);}
  catch(WaitHandleCannotBeOpenedException){return null;}
 }
 async void Permission(){
  if(requesting)return;
  if(!Running()){MessageBox.Show("Najpierw uruchom monitor.");return;}
  requesting=true;
  try{
   string owner=await Task.Run(()=>MonitorId());
   if(cancel==null)cancel=Attach(owner);
   if(cancel!=null){
    if(MessageBox.Show("Czy zakończyć bieżący odczyt liczników Security? Monitor będzie nadal pracował.",Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes)Revoke();
    return;
   }
   if(!Trusted())throw new InvalidDataException();
   if(MessageBox.Show("Włączyć liczniki Security do zatrzymania bieżącego monitora (maks. 72 h)? Odczyt będzie trwał również po zamknięciu samej ikony.\n\nPotwierdź SecurityCounts.exe w systemowym oknie UAC na tym samym koncie. Czytnik zwraca grupy ID, poziomy, liczby i pozycję. Pełne opisy pozostają w Windows. Zgodę możesz wycofać tym samym przyciskiem.","MOON ŁOŚ • Security",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
   if(owner!=await Task.Run(()=>MonitorId()))throw new IOException();
   bool created;cancel=new EventWaitHandle(false,EventResetMode.ManualReset,stopPrefix+owner.Split(' ')[1],out created);
   if(!created){Detach();return;}
   Journal.Log("Security","Żądanie UAC");
   helper=Process.Start(new ProcessStartInfo(readerPath,"session "+owner){UseShellExecute=true,Verb="runas",WorkingDirectory=Path.GetDirectoryName(readerPath),WindowStyle=ProcessWindowStyle.Hidden});
   access.Text="Security   /   Sprawdzam połączenie z czytnikiem…";
   bool ok=await Task.Run(()=>{for(int j=0;j<5;j++)if(Ready())return true;return false;});
   if(cancel==null)return;
   if(!ok)throw new IOException();
   Journal.Log("Security","Czytnik gotowy");access.Text="Security   /   Czekam na pierwsze pełne okno.";access.ForeColor=gold;
   OpenPage(8);studio.SecurityPage();
  }catch(Exception ex){
   Journal.Log("Security","Połączenie",ex.GetType().Name);Revoke();var w=ex as System.ComponentModel.Win32Exception;
   MessageBox.Show(w!=null&&w.NativeErrorCode==1223?"Anulowano zgodę.":ex is InvalidDataException?"Niezgodny czytnik Security. Sprawdź instalację.":"Nie potwierdzono sesji odczytu. Sprawdź monitor i konto administratora.");
  }finally{requesting=false;}
 }
 void MeasureLabel(){
  access.ForeColor=gold;
  if(!Running()){access.Text="Security • monitor zatrzymany";return;}
  if(!snap.ContainsKey("trace")||((A)snap["trace"]).Count==0){access.Text="Security • oczekiwanie na dane";return;}
  var r=(A)((A)snap["trace"])[0];var state=(string)r[6];
  if(!online){access.Text="Security • brak świeżego pomiaru";return;}
  if(state=="OK"){
    access.ForeColor=aqua;access.Text="Security • liczniki OK w oknie "+r[0]+(cancel==null?"":" • UAC");return;
  }
  access.Text="Security • "+(state=="denied"?(cancel==null?"odmowa • włącz UAC":"czekam na odczyt UAC"):state)+" • okno "+r[0];
 }
 async void AccessStatus(){
  if(requesting||verifying)return;verifying=true;
  try{
   if(!Running()){if(cancel!=null)Revoke();MeasureLabel();return;}
   if(cancel==null){MeasureLabel();return;}
   var current=cancel;bool confirmed=await Task.Run(()=>Ready());
   if(current!=cancel||requesting)return;
   if(!confirmed){access.ForeColor=gold;access.Text="Security • brak potwierdzenia połączenia";if(++fails>=3){Journal.Log("Security","Utrata połączenia","LUKA");Revoke();}return;}
   fails=0;MeasureLabel();
  }catch(Exception e){Journal.Log("Security","Kontrola czytnika",e.GetType().Name);access.Text="Security • błąd kontroli sesji";access.ForeColor=gold;}finally{verifying=false;}
 }
 async void RestoreReader(){
  if(!Running())return;
  try{
   string owner=await Task.Run(()=>MonitorId());
   if(IsDisposed||requesting||cancel!=null)return;
   cancel=Attach(owner);if(cancel!=null)Journal.Log("Security","Ponowne połączenie");
  }catch(Exception e){Journal.Log("Security","Stan monitora",e.GetType().Name);}
  AccessStatus();
 }
 void SecuritySummary(){
  try{
   var d=new JavaScriptSerializer().Deserialize<D>(State());var last=(D)((A)d["latest"])[0];
   object n=((A)last["counts"])[3];
   bool fresh=LiveState(d,(string)last["utc"]);
   string summary=(fresh?"Ostatni pomiar":"Pomiar historyczny")+" • okno "+((int)last["i"]+1);
   if(!(n is int)){logInfo.Text=summary+" • brak danych Security";details.Text="Użyj przycisku Security (UAC). Odczyt liczników wymaga potwierdzenia Windows.";return;}
   var groups=(A)((A)last["top"])[3];
   foreach(A item in groups){
    var key=((string)item[0]).Split('/');
    eventsList.Items.Add(new ListViewItem(new[]{DateTime.Parse((string)last["utc"]).ToLocalTime().ToString("dd.MM HH:mm:ss"),key[0],"Security • "+item[1]+" zdarzeń",key[1],"agregat"}));
   }
   logInfo.Text=summary+" • Security • zliczono "+n+" • do 5 najczęstszych grup ID i poziomu";
   details.Text="Widzisz metadane zapisane przez monitor. Kompletność i źródło sprawdzisz w sekcji Kanały 72 h. Pełne opisy wymagają Podglądu Windows (UAC).";
  }catch{logInfo.Text="Security • nie udało się potwierdzić pomiaru";details.Text="Sprawdź kanały i diagnostykę.";}
 }
}
