using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;
using System.Collections.Generic;
using System.Linq;

// Local control page. No request bodies, filesystem routes or external calls.
sealed class WebObservation : IDisposable {
 readonly TcpListener listener=new TcpListener(IPAddress.Loopback,0);
 readonly object gate=new object();
 readonly Queue<string> recent=new Queue<string>();
 readonly bool persist;
 volatile bool stopping;
 public string Address {get;private set;}
 public int Requests,Responses,Failures,Missing,Slow;
 public WebObservation(bool save){persist=save;}
 public void Start(){
  listener.Start(8);Address="http://127.0.0.1:"+((IPEndPoint)listener.LocalEndpoint).Port+"/";
  Task.Run((Action)Serve);
 }
 void Serve(){
  while(!stopping){
   TcpClient peer;
   try{peer=listener.AcceptTcpClient();}catch(Exception e){if(!stopping)Record(0,0,e.GetType().Name);return;}
   using(peer){
    lock(gate)Requests++;
    var clock=Stopwatch.StartNew();
    try{
     peer.ReceiveTimeout=1200;peer.SendTimeout=1200;
     var stream=peer.GetStream();var buf=new byte[4096];int size=0;
     while(size<buf.Length&&clock.ElapsedMilliseconds<2000){
      int n=stream.Read(buf,size,buf.Length-size);if(n==0)break;size+=n;
      if(Encoding.ASCII.GetString(buf,0,size).Contains("\r\n\r\n"))break;
     }
     string input=Encoding.ASCII.GetString(buf,0,size);
     string first=input.Split('\r')[0];
     bool valid=input.Contains("\r\n\r\n")&&first.StartsWith("GET ",StringComparison.Ordinal);
     bool ok=first=="GET / HTTP/1.1"||first=="GET / HTTP/1.0"||first=="GET /health HTTP/1.1"||first=="GET /health HTTP/1.0";
     int code=!valid?400:ok?200:404;
     string body=code==200?"MOON LOS | Local observation | OK\n":"Unavailable\n";
     string status=code==200?"200 OK":code==404?"404 Not Found":"400 Bad Request";
     var bytes=Encoding.ASCII.GetBytes("HTTP/1.1 "+status+"\r\nConnection: close\r\nContent-Type: text/plain; charset=us-ascii\r\nCache-Control: no-store\r\nContent-Length: "+body.Length+"\r\n\r\n"+body);
     stream.Write(bytes,0,bytes.Length);Record(code,clock.ElapsedMilliseconds,"");
    }catch(Exception e){Record(0,clock.ElapsedMilliseconds,e.GetType().Name);}
   }
  }
 }
 void Record(int code,long ms,string error){
  lock(gate){
   if(code==0)Failures++;else Responses++;
   if(code>=400)Missing++;
   if(ms>=1000)Slow++;
   recent.Enqueue(DateTime.UtcNow.ToString("HH:mm:ss.fff")+" UTC    "+(code==0?error:"HTTP "+code)+"    "+ms+" ms"+(code>=400||code==0||ms>=1000?"    • do sprawdzenia":""));
   if(recent.Count>60)recent.Dequeue();
  }
  if(persist)Journal.Log("WWW","Odczyt",code==0?error:code.ToString(),ms);
 }
 public string Snapshot(){
  lock(gate)return "Od uruchomienia    •    połączenia "+Requests+"    •    odpowiedzi "+Responses+"    •    HTTP 4xx "+Missing+"    •    błędy transportu "+Failures+"    •    ≥ 1 s "+Slow+"\r\n\r\n"+string.Join("\r\n",recent.Reverse());
 }
 public void Dispose(){stopping=true;listener.Stop();}
 public static void Check(){
  using(var w=new WebObservation(false)){
   w.Start();
   foreach(string path in new[]{"health","example"}){
    var req=(HttpWebRequest)WebRequest.Create(w.Address+path);req.Proxy=null;req.Timeout=4000;
    int status;
    try{using(var resp=(HttpWebResponse)req.GetResponse())status=(int)resp.StatusCode;}
    catch(WebException e){using(var resp=(HttpWebResponse)e.Response){if(resp==null)throw;status=(int)resp.StatusCode;}}
    if(status!=(path=="health"?200:404))throw new Exception("HTTP status");
   }
   if(!System.Threading.SpinWait.SpinUntil(()=>{lock(w.gate)return w.Responses==2;},2000)||!w.Snapshot().Contains("404    ")||!w.Snapshot().Contains("do sprawdzenia"))throw new Exception("HTTP evidence");
   lock(w.gate)if(w.Requests!=2||w.Responses!=2||w.Missing!=1||w.Failures!=0)throw new Exception("HTTP coverage");
  }
 }
}
partial class Studio {
 WebObservation localWeb;
 Panel webView;
 Label webAddress;
 TextBox webData;
 Timer webRefresh=new Timer{Interval=1000};
 void RefreshWeb(){
  webAddress.Text=localWeb==null?"Usługa zatrzymana":"Tylko ten komputer    •    "+localWeb.Address+"    •    GET /health";
  if(localWeb!=null)webData.Text=(Journal.failed?"UWAGA • błąd diagnostyki, sprawdź trwałość zapisu.\r\n":"")+localWeb.Snapshot();
 }
 void StartWeb(){
  if(localWeb!=null)return;
  var w=new WebObservation(true);
  try{w.Start();localWeb=w;Journal.Log("WWW","Start",w.Address);}
  catch(Exception e){w.Dispose();webData.Text="Błąd uruchomienia • "+e.GetType().Name;}
  RefreshWeb();
 }
 void StopWeb(){if(localWeb!=null){localWeb.Dispose();localWeb=null;Journal.Log("WWW","Stop");}RefreshWeb();}
 void InitWeb(){
  webView=new Panel{Dock=DockStyle.Fill,BackColor=bg,Visible=false};pages[2].Controls.Add(webView);
  webData=new TextBox{Dock=DockStyle.Fill,BackColor=card,ForeColor=fg,ReadOnly=true,Multiline=true,ScrollBars=ScrollBars.Vertical};
  webView.Controls.Add(webData);
  webView.Controls.Add(Line("Ostatnie 60 wyników. Każde połączenie obsługuje jedno żądanie. Błąd HTTP lub czas ≥ 1 s wymaga sprawdzenia. Historia w F8 → Działanie aplikacji. Brak zapisu treści.",56,muted));
  webAddress=Line("",42,accent);webView.Controls.Add(webAddress);
  var bar=Bar(50);
  Add(bar,Btn("Wróć do grafu",()=>webView.Hide()),Btn("Uruchom WWW",StartWeb),Btn("Zatrzymaj WWW",StopWeb),Btn("Otwórz /health",()=>{if(localWeb!=null)Process.Start(localWeb.Address+"health");}));
  webView.Controls.Add(bar);webRefresh.Tick+=(s,e)=>{if(webView.Visible)RefreshWeb();};webRefresh.Start();
  Disposed+=(s,e)=>{webRefresh.Dispose();StopWeb();};
 }
}
