using System;
using System.IO;
using System.Linq;
using System.Diagnostics;
using System.Collections;
using System.Collections.Generic;
using System.Text;
using System.Threading;
using System.Web.Script.Serialization;
using D=System.Collections.Generic.Dictionary<string,object>;
using A=System.Collections.ArrayList;

sealed class BasisChoice {
 public string key{get;set;} public string basis{get;set;} public string title{get;set;}
 public override string ToString(){return title;}
}
sealed class EngineResult {
 public string name{get;set;} public string why{get;set;} public int val{get;set;} public int[] inputs{get;set;}
}
sealed class WindowAnalysis {
 public bool pending{get;set;} public string key{get;set;} public string run{get;set;} public string utc{get;set;}
 public int number{get;set;} public string hash{get;set;} public string error{get;set;}
 public string preview{get;set;} public string later{get;set;} public string[] pages{get;set;}
 public string mode{get;set;} public string case_id{get;set;} public string basis{get;set;}
 public string record{get;set;} public string redacted{get;set;} public string text{get;set;}
 public BasisChoice[] choices{get;set;} public long cost; public double workerMs;
 public Dictionary<string,string> objects{get;set;} public string[][] edges{get;set;}
 public EngineResult[] engine{get;set;}
 public static JavaScriptSerializer Json(){return new JavaScriptSerializer{MaxJsonLength=16000000,RecursionLimit=80};}
 public static string ReadLine(TextReader reader){
  var line=new StringBuilder();
  int c;
  while((c=reader.Read())>=0&&c!=10){
   if(line.Length>=16000000)throw new IOException("Za duży wynik. Zachowano historię.");
   if(c!=13)line.Append((char)c);
  }
  if(line.Length==0)throw new IOException("Brak odpowiedzi analizy.");
  return line.ToString();
 }
 static void Send(Process p,object message){
  var bytes=Encoding.UTF8.GetBytes(Json().Serialize(message)+"\n");
  var stream=p.StandardInput.BaseStream;stream.Write(bytes,0,bytes.Length);stream.Flush();
 }
 static object Evaluate(D request,List<Rule> definition){
  var rows=(A)request["rows"];var engine=new Engine(definition,rows);
  int last=rows.Count-1;
  return new {token=request["token"],definition=definition,required=Engine.RequiredHistory(definition),
   rules=definition.Select((q,j)=>new EngineResult{name=q.Name,inputs=q.Inputs,val=engine.val[last][j],why=engine.why[last][j]}).ToArray()};
 }
 public static bool IsExperimental(D req){return req.ContainsKey("mode")&&Equals(req["mode"],WindowHypotheses.ExperimentalMode);}
 public static bool IsConsolidated(D req){return req.ContainsKey("mode")&&Equals(req["mode"],WindowHypotheses.ConsolidatedMode);}
 public static void CheckExperimental(D req,WindowAnalysis result){
  if(!IsExperimental(req)&&!IsConsolidated(req))return;
  string expected=IsConsolidated(req)?WindowHypotheses.ConsolidatedMode:WindowHypotheses.ExperimentalMode;
  string marker=IsConsolidated(req)?"Tryb: RAPORT OPERATORSKI K3 (doradczy)":"Tryb: EKSPERYMENTALNY I1 (candidate-only / native Bielik)";
  if(result==null||String.IsNullOrWhiteSpace(result.text)||result.mode!=expected
     ||!Equals(result.hash,req["hash"])||!Equals(result.run,req["run"])||!Equals(result.utc,req["utc"])
     ||result.number!=(int)req["i"]+1||!Equals(result.case_id,req["case"])||!Equals(result.basis,req["basis"])
     ||!result.text.Contains("Snapshot SHA256: "+result.hash)
     ||!result.text.Contains(marker))
   throw new IOException("Nie potwierdzono powiązania raportu eksperymentalnego z wybraną migawką.");
 }
 public static WindowAnalysis Read(string root,WindowRoute route,List<Rule> definition,D req,CancellationToken cancel){
  cancel.ThrowIfCancellationRequested();
  if(!Tray.Verified(root))throw new IOException("Niezgodne sumy silnika.");
  var js=Json();
  req["i"]=route.Number-1;req["utc"]=route.Utc;req["run"]=route.Run;req["case"]=route.Case;req["basis"]=route.Basis;
  req["depth"]=Engine.RequiredHistory(definition);req["feeds"]=definition.Any(q=>q.Op==6);
  var start=new ProcessStartInfo(Journal.Python(),"-I -S -B -X utf8 window_analysis.py"){
   WorkingDirectory=Tray.EngineFolder(root),UseShellExecute=false,CreateNoWindow=true,
   RedirectStandardInput=true,RedirectStandardOutput=true,StandardOutputEncoding=Encoding.UTF8};
  using(var p=Process.Start(start)){
   Action stop=()=>{try{if(!p.HasExited)p.Kill();}catch(InvalidOperationException){}catch(System.ComponentModel.Win32Exception){}};
   using(cancel.Register(stop))
   using(var deadline=new Timer(s=>stop(),null,req.ContainsKey("mode")&&(Equals(req["mode"],"ai")||Equals(req["mode"],"reconstruct")||IsExperimental(req)||IsConsolidated(req))?125000:12000,Timeout.Infinite)){
    try{
     Send(p,req);
     string raw=ReadLine(p.StandardOutput);
     if(raw.StartsWith("{\"rows\"")){
      var data=js.Deserialize<D>(raw);
      if(((A)data["rows"]).Count==0||(int)((A)((A)data["rows"])[((A)data["rows"]).Count-1])[0]!=route.Number)
       throw new IOException("Rozbieżna projekcja.");
      Send(p,Evaluate(data,definition));
      raw=ReadLine(p.StandardOutput);
     }
     if(!p.WaitForExit(1500)||p.ExitCode!=0)throw new IOException("Analiza przerwana.");
     cancel.ThrowIfCancellationRequested();
     var result=js.Deserialize<WindowAnalysis>(raw);
     if(result.error!=null)throw new IOException(result.error);
     CheckExperimental(req,result);
     if(result.text==null&&(!route.Matches(result)||result.pages.Length!=7))throw new IOException("Inna sprawa lub okno.");
     result.workerMs=p.TotalProcessorTime.TotalMilliseconds;result.cost=raw.Length*3L;return result;
    }finally{stop();}
   }
  }
 }
}
partial class Studio {
 public List<Rule> AnalysisRules(){return WindowAnalysis.Json().Deserialize<List<Rule>>(WindowAnalysis.Json().Serialize(rules));}
}
