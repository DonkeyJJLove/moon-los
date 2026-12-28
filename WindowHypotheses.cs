using System;
using System.IO;
using System.Threading;
using System.Collections.Generic;

static class WindowHypotheses {
 static int busy;
 public const string ExperimentalMode="reconstruct_candidate_native";
 public const string ConsolidatedMode="reconstruct_k3";
 public const string ConsolidatedLabel="Raport operatorski K3/K4";
 public const string ExperimentalLabel="Eksperyment I1: kandydaci / Bielik native";
 public static Dictionary<string,object> RequestOptions(WindowRoute route,string hash,bool blind,bool hunter,bool autonomous,bool experimental,bool consolidated=false){
  if(consolidated&&(!autonomous||experimental||hash==null||!System.Text.RegularExpressions.Regex.IsMatch(hash,"^[a-f0-9]{64}$")))throw new InvalidOperationException("K3 wymaga migawki okna.");
  if(experimental&&(!autonomous||String.IsNullOrEmpty(route.Case)||String.IsNullOrEmpty(route.Basis)
     ||hash==null||!System.Text.RegularExpressions.Regex.IsMatch(hash,"^[a-f0-9]{64}$")))
   throw new InvalidOperationException("Eksperyment wymaga wybranej sprawy, podstawy i migawki.");
  return new Dictionary<string,object>{
   {"mode",experimental?ExperimentalMode:consolidated?ConsolidatedMode:autonomous?"reconstruct":"ai"},{"hash",hash},
   {"basis",route.Basis},{"blind",blind},{"question",hunter?"hunter":"window"}};
 }
 public static WindowAnalysis Compare(string root,WindowRoute route,List<Rule> rules,string hash,
                                      bool blind,bool hunter,CancellationToken token,bool autonomous=false,bool experimental=false,bool consolidated=false){
  var options=RequestOptions(route,hash,blind,hunter,autonomous,experimental,consolidated);
  if(!autonomous&&!File.Exists(Path.Combine(root,"STOP")))throw new InvalidOperationException("Analiza AI wymaga zatrzymanego archiwum.");
  if(Interlocked.Exchange(ref busy,1)!=0)throw new InvalidOperationException("Porównanie już trwa.");
  try{
   return WindowAnalysis.Read(root,route,rules,options,token);
  }finally{Interlocked.Exchange(ref busy,0);}
 }
}
