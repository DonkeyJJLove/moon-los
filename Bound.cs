using System;
using System.IO;
using System.Drawing;
using System.Diagnostics;
using System.Windows.Forms;
using System.Threading;
using System.Threading.Tasks;
using System.Security.Cryptography;
partial class Tray {
 static string readerPath=@"C:\Program Files\MOON-LOS\SecurityCounts.exe";
 EventWaitHandle cancel;
 Process helper;
 bool requesting;
 Label access;
 bool Trusted(){
  using(var sha=SHA256.Create())using(var file=File.OpenRead(readerPath))
   return BitConverter.ToString(sha.ComputeHash(file)).Replace("-","")==ReaderPin.Sha256;
 }
 void Revoke(){
  if(cancel!=null){cancel.Set();cancel.Dispose();cancel=null;}
  if(helper!=null){helper.Dispose();helper=null;}
  access.Text="Security   /   Zgoda sesyjna wyłączona. Bezpośredni dostęp zależy od konta Windows.";
 }
 static bool Ready(){
  using(var p=Process.Start(new ProcessStartInfo(readerPath,"read -2"){WorkingDirectory=Path.GetDirectoryName(readerPath),UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true})){
   return p.WaitForExit(3000)&&p.ExitCode==0&&p.StandardOutput.ReadLine()=="READY";
  }
 }
 async void Permission(){
  if(requesting)return;
  if(cancel!=null){Revoke();return;}
  if(!Running()){MessageBox.Show("Najpierw uruchom monitor.");return;}
  if(MessageBox.Show("Czy włączyć odczyt Security do zamknięcia aplikacji lub zatrzymania monitora (maks. 72 h)?\n\nWindows poprosi o zgodę na SecurityCounts.exe. Użyj tego samego konta administratora. Czytnik zwraca grupy ID, poziomy, liczby i pozycję w dzienniku. Pierwszy odczyt obejmuje do 30 minut. Pełne opisy zdarzeń pozostają w Windows.\n\nPonowne kliknięcie wyłącza czytnik. Nie zmieniamy uprawnień konta.","MOON ŁOŚ • Security",MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
  requesting=true;
  try{
   if(!Trusted())throw new IOException();
   string id=Guid.NewGuid().ToString("N");
   cancel=new EventWaitHandle(false,EventResetMode.ManualReset,@"Local\LosStop"+id);
   Journal.Log("Security","Żądanie UAC");helper=Process.Start(new ProcessStartInfo(readerPath,"session "+Process.GetCurrentProcess().Id+" "+id){UseShellExecute=true,Verb="runas",WorkingDirectory=Path.GetDirectoryName(readerPath),WindowStyle=ProcessWindowStyle.Hidden});
   access.Text="Security   /   Sprawdzam połączenie z czytnikiem…";
   bool ok=await Task.Run(()=>{for(int j=0;j<5;j++)if(Ready())return true;return false;});
   if(cancel==null)return;
   if(!ok)throw new IOException();Journal.Log("Security","Czytnik gotowy");
   access.Text="Security   /   Czytnik działa. Sprawdź najbliższe okno. Kliknij ponownie, aby wyłączyć.";
   OpenPage(2);search.Clear();
  }catch(Exception ex){
   Journal.Log("Security","Połączenie",ex.GetType().Name);Revoke();var w=ex as System.ComponentModel.Win32Exception;
   MessageBox.Show(w!=null&&w.NativeErrorCode==1223?"Anulowano zgodę.":"Nie potwierdzono sesji odczytu. Sprawdź konto administratora i uprawnienia do Security.");
  }finally{requesting=false;}
 }
 bool verifying; async void AccessStatus(){
  if(cancel==null){access.Text="Security • dostęp według konta Windows";return;}if(requesting||verifying)return; verifying=true;
  try{
   if(!Running()){Revoke();return;} var current=cancel; bool confirmed=await Task.Run(()=>Ready());if(current!=cancel)return;if(!confirmed){access.Text="Security / Brak potwierdzenia połączenia. Wyłącz i ponów zgodę.";return;}
   if(snap.ContainsKey("trace")&&((System.Collections.ArrayList)snap["trace"]).Count>0){
    var r=(System.Collections.ArrayList)((System.Collections.ArrayList)snap["trace"])[0];
    access.Text="Security   /   Czytnik włączony    •    Okno "+r[0]+"    •    "+r[6]+"    •    Kliknij ponownie, aby wyłączyć";
   }
  }catch{Revoke();}finally{verifying=false;}
 }
}
