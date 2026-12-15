using System;
using System.IO;
using System.IO.Pipes;
using System.Security.Principal;
using System.Security.AccessControl;
using System.Diagnostics;
using System.Diagnostics.Eventing.Reader;
using System.Collections.Generic;
using System.Runtime.InteropServices;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Globalization;
using System.Reflection;
[assembly:AssemblyTitle("MOON LOS - Security event counters")]
[assembly:AssemblyDescription("Read-only Windows Security event counters")]
class Reader {
 static string name="MoonLosSecurity4_"+Process.GetCurrentProcess().SessionId;
 [DllImport("kernel32.dll")]static extern bool GetNamedPipeServerProcessId(IntPtr handle,out uint id);
 [DllImport("kernel32.dll")]static extern IntPtr OpenProcess(uint rights,bool inherit,uint pid);
 [DllImport("kernel32.dll",CharSet=CharSet.Unicode)]static extern bool QueryFullProcessImageName(IntPtr h,int flags,System.Text.StringBuilder buf,ref int n);
 [DllImport("kernel32.dll")]static extern bool CloseHandle(IntPtr h);
 static bool Same(NamedPipeClientStream c){
  uint pid;if(!GetNamedPipeServerProcessId(c.SafePipeHandle.DangerousGetHandle(),out pid))return false;
  IntPtr h=OpenProcess(4096,false,pid);if(h==IntPtr.Zero)return false;
  try{int n=1024;var b=new System.Text.StringBuilder(n);return QueryFullProcessImageName(h,0,b,ref n)&&String.Equals(b.ToString(),Assembly.GetExecutingAssembly().Location,StringComparison.OrdinalIgnoreCase);}finally{CloseHandle(h);}
 }
 static long Edge(bool reverse){
  var q=new EventLogQuery("Security",PathType.LogName,"*");q.ReverseDirection=reverse;
  using(var r=new EventLogReader(q))using(var e=r.ReadEvent())return e==null?0:e.RecordId.Value;
 }
 static string Sample(long cursor){
  long last=Edge(true),first=Edge(false),at=cursor;
  bool gap=cursor>last||(cursor>=0&&cursor+1<first);
  if(cursor>last)at=0;
  string filter=at<0?"*[System[TimeCreated[timediff(@SystemTime) <= 1800000] and EventRecordID <= "+last+"]]":"*[System[EventRecordID > "+at+" and EventRecordID <= "+last+"]]";
  var groups=new Dictionary<string,int>();int count=0;
  using(var r=new EventLogReader(new EventLogQuery("Security",PathType.LogName,filter))){
   while(count<4096)using(var e=r.ReadEvent()){
    if(e==null)break;
    long id=e.RecordId.Value;if(id<=at||id>last)throw new IOException();
    at=id;string key=e.Id+"/"+(e.Level??0);
    int prior;groups.TryGetValue(key,out prior);groups[key]=prior+1;count++;
   }
  }
  if(count==0){if(at>=0&&last>at)throw new IOException();at=last;}
  return new JavaScriptSerializer().Serialize(new {ok=true,count=count,to=at,gap=gap,more=at<last,groups=groups,source="UAC"});
 }
 static int Client(long cursor){
  using(var c=new NamedPipeClientStream(".",name,PipeDirection.InOut,PipeOptions.None,TokenImpersonationLevel.Anonymous)){
   c.Connect(400);if(!Same(c))return 5;
   var w=new BinaryWriter(c);w.Write(cursor);w.Flush();
   string result=new BinaryReader(c).ReadString();
   if(result=="")return 6;Console.WriteLine(result);return 0;
  }
 }
 static int Serve(int pid,Guid token){
  using(var parent=Process.GetProcessById(pid))
  using(var stop=EventWaitHandle.OpenExisting(@"Local\LosStop"+token.ToString("N"),EventWaitHandleRights.Synchronize)){
   if(parent.SessionId!=Process.GetCurrentProcess().SessionId)return 7;
   var acl=new PipeSecurity();acl.SetAccessRuleProtection(true,false);
   acl.AddAccessRule(new PipeAccessRule(new SecurityIdentifier(WellKnownSidType.NetworkSid,null),PipeAccessRights.FullControl,AccessControlType.Deny));
   acl.AddAccessRule(new PipeAccessRule(WindowsIdentity.GetCurrent().User,PipeAccessRights.FullControl,AccessControlType.Allow));
   Edge(true);
   var sw=Stopwatch.StartNew();
   using(var server=new NamedPipeServerStream(name,PipeDirection.InOut,1,PipeTransmissionMode.Byte,PipeOptions.Asynchronous,8192,8192,acl)){
    while(!parent.HasExited&&!stop.WaitOne(0)&&sw.Elapsed.TotalHours<72){
     var wait=server.BeginWaitForConnection(null,null);
     while(!wait.AsyncWaitHandle.WaitOne(250))if(parent.HasExited||stop.WaitOne(0)||sw.Elapsed.TotalHours>=72)return 0;
     server.EndWaitForConnection(wait);
     var task=Task.Run(()=>{try{
      long n=new BinaryReader(server).ReadInt64();
      var w=new BinaryWriter(server);w.Write(n== -2?"READY":n>=-1?Sample(n):"");w.Flush();server.WaitForPipeDrain();
     }catch{}});
     if(!task.Wait(8000))return 8;
     server.Disconnect();
    }
   }
  }return 0;
 }
 static int Main(string[] a){
  try{
   if(a.Length==2&&a[0]=="read"){long n=long.Parse(a[1]);var t=Task.Run(()=>Client(n));return t.Wait(6500)?t.Result:9;}
   if(a.Length==3&&a[0]=="session")return Serve(int.Parse(a[1]),Guid.ParseExact(a[2],"N"));
   return 2;
  }catch{return 3;}
 }
}
