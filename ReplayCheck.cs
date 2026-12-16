// Optional console validation. Accept a read-only projection on stdin, print only counts.
using System;
using System.Linq;
using System.Collections.Generic;
using System.Web.Script.Serialization;
using A=System.Collections.ArrayList;
class ReplayCheck {
 static int Main(){
  var js=new JavaScriptSerializer{MaxJsonLength=128000000};
  A data=(A)js.Deserialize<Dictionary<string,object>>("{\"rows\":"+Console.In.ReadToEnd()+"}")["rows"];
  var rules=Engine.Default();
  var full=new Engine(rules,data);
  int h=Engine.RequiredHistory(rules);
  Console.WriteLine("n={0} required={1} R5={2} R7+={3} R7-={4} R7?={5}",data.Count,h,full.val.Count(v=>v[15]==1),full.val.Count(v=>v.Last()==1),full.val.Count(v=>v.Last()==0),full.val.Count(v=>v.Last()<0));
  int bad=0;
  foreach(int size in new[]{15,60,120,360}){
   int before=0,after=0,n=0;
   for(int start=0;start+size<=data.Count;start++){
    int left=Math.Max(0,start-h);
    // Only the first h cells can differ. The remainder depends exclusively on visible inputs.
    var first=data.GetRange(start,Math.Min(h,size));
    var old=new Engine(rules,first);
    var replay=new Engine(rules,first,data.GetRange(left,start-left));
    for(int j=0;j<first.Count;j++){
     before+=old.val[j][15]!=full.val[start+j][15]?1:0;
     after+=replay.val[j].SequenceEqual(full.val[start+j])?0:1;n++;
    }
   }
   Console.WriteLine("size={0} boundary={1} beforeR5={2} afterAny={3}",size,n,before,after);bad+=after;
  }
  return bad>0?1:0;
 }
}
