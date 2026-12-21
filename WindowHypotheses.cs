using System;
using System.IO;
using System.Threading;
using System.Collections.Generic;

static class WindowHypotheses {
 static int busy;
 public static WindowAnalysis Compare(string root,WindowRoute route,List<Rule> rules,string hash,
                                      bool blind,bool hunter,CancellationToken token,bool autonomous=false){
  if(!autonomous&&!File.Exists(Path.Combine(root,"STOP")))throw new InvalidOperationException("Analiza AI wymaga zatrzymanego archiwum.");
  if(Interlocked.Exchange(ref busy,1)!=0)throw new InvalidOperationException("Porównanie już trwa.");
  try{
   return WindowAnalysis.Read(root,route,rules,new Dictionary<string,object>{
    {"mode",autonomous?"reconstruct":"ai"},{"hash",hash},{"basis",route.Basis},{"blind",blind},{"question",hunter?"hunter":"window"}},token);
  }finally{Interlocked.Exchange(ref busy,0);}
 }
}
