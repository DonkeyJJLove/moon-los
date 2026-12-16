using System;
using System.Collections.Generic;
using System.Linq;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;
public class Rule {
 public string Name {get;set;} public int Op{get;set;} public int N{get;set;} public int[] Inputs{get;set;}
 public string FeedName{get;set;} public int Channel{get;set;} public int Event{get;set;}
 public Rule(){}
 public Rule(string title,int op,int n,params int[] sources){Name=title;Op=op;N=n;Inputs=sources;}
 public override string ToString(){return Name;}
}
class Engine {
 public static string[] Names={"System","Application","Defender","Security","Zapora","Ochrona","Bielik","GPT-OSS","Identyfikatory AI","Ślad decyzji","Próba kontrolna"};
 public static string[] Ops={"Wszystkie","Co najmniej K","Ciągłość N okien","Liczba zdarzeń ≤ N","Jeśli A, to B","Zgodność A i B","Źródło dodatkowe ≤ N"};
 public static string[] States={"brak danych","niespełniony","spełniony"};
 public List<Rule> rules=new List<Rule>();
 public List<int[]> val=new List<int[]>();public List<string[]> why=new List<string[]>();
 public int[] depth;
 public static List<Rule> Default(){
  var r=Names.Select(x=>new Rule(x,-1,0)).ToList();
  r.Add(new Rule("Pokrycie",0,0,0,1,2,3));
  r.Add(new Rule("Stan ochrony",0,0,4,5));
  r.Add(new Rule("Oceny agentów",0,0,6,7,8));
  r.Add(new Rule("Wiarygodność AI",0,0,13,10));
  r.Add(new Rule("Ciągłość kanałów",2,3,11));
  r.Add(new Rule("Spójność decyzji",4,0,13,9));
  r.Add(new Rule("Łączna ocena",0,0,12,14,15,16,9));
  return r;
 }
 public static int Vote(int[] a,int k){int yes=a.Count(v=>v==1);return yes>=k?1:yes+a.Count(v=>v<0)<k?0:-1;}
 public static string Key(int k){return k<4?"K"+(k+1):k<11?"S"+(k-3):"R"+(k-10);}
 public static string Priority(object n){return n==null?"brak":(int)n==-1?"luka":(int)n==0?"bez wskazań":(int)n==1?"błąd":(int)n==2?"krytyczne":"Defender 1116";}
 public static int Sum(A f,int id,int level){return ((D)f[2]).Where(x=>(id==0||x.Key.StartsWith(id+"/"))&&(level==0||x.Key.EndsWith("/"+level))).Sum(x=>(int)x.Value);}
 public static string Formula(Rule r){
  if(r.Op<0)return "Źródło pomiaru";
  if(r.Op==6)return r.FeedName+" ≤ "+r.N;
  if(r.Op==3)return Names[r.Channel]+"   /   "+(r.Event==0?"wszystkie ID":"ID "+r.Event)+"   ≤ "+r.N;
  return Ops[r.Op]+(r.Op==1||r.Op==2?"  "+r.N:"")+"   ( "+string.Join(", ",r.Inputs.Select(Key))+" )";
 }
 public static int RequiredHistory(List<Rule> rules){
  var h=new int[rules.Count];
  for(int j=11;j<h.Length;j++){
   var q=rules[j];
   h[j]=q.Inputs.Select(i=>h[i]).DefaultIfEmpty(0).Max()+(q.Op==2?q.N-1:0);
  }
  return h.Max();
 }
 public A source;
 public int offset;
 public List<int[]> all;
 public Engine(List<Rule> r,A rows,A prefix=null){
  source=new A();if(prefix!=null)source.AddRange(prefix);
  offset=source.Count;source.AddRange(rows);rows=source;
  if(r==null||r.Count<12||r.Count>50)throw new Exception("Wymagany jest graf z 12–50 węzłami.");
  rules=r;depth=new int[r.Count];
  for(int j=0;j<r.Count;j++){
   var x=r[j];
   if(x==null||String.IsNullOrWhiteSpace(x.Name)||x.Name.Length>36||r.Take(j).Any(z=>z.Name.Equals(x.Name,StringComparison.OrdinalIgnoreCase)))throw new Exception("Wybierz unikalną nazwę węzła.");
   if(j<11){if(x.Name!=Names[j]||x.Op!= -1||x.Inputs.Length>0)throw new Exception("Źródło zmienione.");continue;}
   int[] a=x.Inputs;
   if(x.Op==6 && a!=null && a.Length==0 && !String.IsNullOrEmpty(x.FeedName)&&x.N>=0&&x.N<=65535)continue;
   if(a==null||a.Length==0||a.Any(k=>k<0||k>=j)||a.Distinct().Count()!=a.Length||x.Op<0||x.Op>5||x.N<0||x.N>65535||
    (x.Op==1&&(x.N<1||x.N>a.Length))||(x.Op==2&&(a.Length!=1||x.N<1||x.N>120))||
    (x.Op==3&&(a.Length!=1||a[0]!=x.Channel||x.Channel<0||x.Channel>3||x.Event<0||x.Event>65535))||
    (x.Op>=4&&a.Length!=2))throw new Exception("Sprawdź wejścia, kolejność i próg reguły "+x.Name);
   depth[j]=1+a.Max(k=>depth[k]);
  }
  DateTime prev=DateTime.MinValue;int streak=0;int last=0;
  foreach(A row in rows){
   DateTime t=DateTime.Parse((string)row[1]).ToUniversalTime();double dt=(t-prev).TotalSeconds;
   streak=dt>0&&dt<=90&&(int)row[0]==last+1?streak+1:1;prev=t;last=(int)row[0];
   A feeds=(A)row[2],models=(A)row[3];
   var v=new int[r.Count];var w=new string[r.Count];val.Add(v);why.Add(w);
   for(int j=0;j<4;j++){A f=(A)feeds[j];v[j]=(string)f[0]=="OK"?1:-1;w[j]=f[3]+" • "+f[0]+"   "+f[4]+"    |    Zdarzenia "+(f[1]??"—")+"    "+string.Join("    ",((D)f[2]).Select(z=>z.Key+" × "+z.Value));}
   int expected=Sum((A)feeds[2],1116,0)>0?3:feeds.Cast<A>().Any(f=>Sum(f,0,1)>0)?2:feeds.Cast<A>().Any(f=>Sum(f,0,2)>0)?1:v.Take(4).Any(x=>x<0)?-1:0;
   v[4]=(int)row[4];v[5]=(int)row[5];w[4]="Wymagane aktywne profile Domain, Private i Public.";w[5]="Usługa, antywirus, ochrona w czasie rzeczywistym, sygnatury i dziennik zdarzeń.";
   for(int j=0;j<2;j++){A m=(A)models[j];v[6+j]=m[0]==null?-1:(int)m[0]==expected?1:0;w[6+j]=m[4]+"   •   "+m[2]+" ms    |    Ocena "+Priority(m[0])+"    |    Reguła "+Priority(expected);}
   v[8]=Vote(models.Cast<A>().Select(m=>(int)m[1]).ToArray(),2);w[8]="Identyfikatory zgłoszone przez lokalne API   •   "+string.Join("    ",models.Cast<A>().Select(m=>m[4].ToString()));
   v[9]=(int)row[6];w[9]=row[10]+" → "+row[11]+"    |    "+row[7]+"    |    propozycja "+row[8]+"    |    zapis "+row[9]+"    |    rewizja "+(row[12]??"—")+"    |    kontrola skrótu i zgodności wpisu";
   v[10]=Vote(models.Cast<A>().Select(m=>m[3]==null?-1:Equals(m[3],row[13])?1:0).ToArray(),2);w[10]="Próba syntetyczna. Wzorzec "+row[13]+"    |    "+string.Join(" / ",models.Cast<A>().Select(m=>(m[3]??"—").ToString()));
   for(int j=11;j<r.Count;j++){
    Rule q=r[j];int[] a=q.Inputs.Select(k=>v[k]).ToArray();
    string proof=string.Join("    ",q.Inputs.Select(k=>Key(k)+" "+States[v[k]+1]));
    switch(q.Op){
     case 0:v[j]=Vote(a,a.Length);break;
     case 1:v[j]=Vote(a,q.N);break;
     case 2:int n=Math.Min(streak,q.N);v[j]=Vote(val.GetRange(val.Count-n,n).Select(b=>b[q.Inputs[0]]).Concat(Enumerable.Repeat(-1,q.N-n)).ToArray(),q.N);proof="Ciągłe okna "+n+" / "+q.N+"   •   przerwa ponad 90 s rozpoczyna nową serię. "+proof;break;
     case 3:int count=Sum((A)feeds[q.Channel],q.Event,0);v[j]=a[0]!=1?-1:count<=q.N?1:0;proof+=a[0]==1?"    •    liczba "+count:"    •    brak pełnego pomiaru";break;
     case 4:v[j]=a[0]!=1?-1:a[1];if(a[0]!=1)proof+="    •    przesłanka niepotwierdzona";break;
     case 6:object item;v[j]=-1;proof="Brak świeżego odczytu";
      if(((D)row[14]).TryGetValue(q.FeedName,out item)){var f=(A)item;v[j]=f[0]==null||f.Count<5||!Equals(f[4],true)?-1:(int)f[0]<=q.N?1:0;proof="Ostatni odczyt "+(f[0]??"—")+" • wiek "+f[1]+" s • odstęp "+f[2]+" s • "+f[3];}break;
     default:v[j]=a.Any(z=>z<0)?-1:a[0]==a[1]?1:0;break;
    }
    if(q.Op==6&&row.Count>15&&((D)row[15]).ContainsKey(q.FeedName)){
     var z=(D)((D)row[15])[q.FeedName];
     proof+="\r\nWewnątrz "+(z["inner"]??"—")+" • brzeg "+(z["edge"]??"—")+" • "+z["quality"]+" • reguła używa tylko ostatniej próbki";
    }
    w[j]=Formula(q)+"\r\n"+proof;
   }
  }
  all=val;
  if(offset>0){val=val.Skip(offset).ToList();why=why.Skip(offset).ToList();}
 }
}
