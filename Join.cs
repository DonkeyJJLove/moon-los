using System;
using System.IO;
using System.Linq;
using System.Drawing;
using System.Diagnostics;
using System.Collections.Generic;
using System.Windows.Forms;
using A=System.Collections.ArrayList;
using D=System.Collections.Generic.Dictionary<string,object>;
partial class Studio {
 public Action<int> OnPage,OnRow;
 public int RangeIndex { set{range.SelectedIndex=value;} }
 public void Locate(string id){
  for(int j=0;j<window.Items.Count;j++)if(window.Items[j].ToString().StartsWith("#"+id+" ")){window.SelectedIndex=j;Page(2);return;}
  UpdateRows();MessageBox.Show("Trwa odświeżanie. Sprawdź wybrany zakres okien.");
 }
 public void Reload(){UpdateRows();}
 public void SecurityPage(){source.SelectedIndex=3;UpdateRows();}
 public bool IsReady{get{return rows.Count>0&&map.model!=null&&proof.Items.Count>0&&history.Items.Count>0&&liveList.Items.Count>0;}}
 bool paused=false;
 public void PauseFeeds(){paused=true;sampler.Stop();footer.Text="Odczyty dodatkowe wstrzymane.";}
 public void ResumeFeeds(){paused=false;sampler.Start();TickFeed();}
 public void BeginLive(){StartWeb();UpdateRows();ResumeFeeds();refresh.Tick+=(s,e)=>UpdateRows();refresh.Start();}
 public void Finish(){
  paused=true;sampler.Stop();refresh.Stop();Dispose();
 }
 public void TestIntegrated(){
  rows=Read(120);if(rows.Count==0)throw new Exception("Brak historii");
  updating=true;for(int j=rows.Count-1;j>=0;j--)window.Items.Add("#"+((A)rows[j])[0]+"   "+Local((A)rows[j]));window.SelectedIndex=0;updating=false;
  var realRows=rows;
  try{
   rows=new A();
   for(int i=0;i<4;i++){
    var cells=new A();for(int k=0;k<4;k++)cells.Add(new A{k==3&&i==0?"brak":"OK",0,new D(),"",""});
    rows.Add(new A{41+i,"2026-01-01T10:0"+i+":00Z",cells,new A{new A{0,1,1,0,"a"},new A{0,1,1,0,"b"}},1,1,1,"","","","","",1,0,new D()});
   }
   var g=new Engine(Engine.Default(),rows);
   if(!TraceResult(g,2).Contains("R7 → R5 → R1 → K4 Security #41")||g.val[3].Last()!=1)throw new Exception("Ślad ciągłości");
   ((A)rows[3])[1]=((A)rows[2])[1];
   if(new Engine(Engine.Default(),rows).val[3].Last()!=-1)throw new Exception("Powtórzony czas");
  }finally{rows=realRows;}
  Play();CoveragePlan.Check();WebObservation.Check();Page(2);coverage.Show();coverage.BringToFront();RefreshCoverage();
  if(coverageList.Items.Count<4||coverageSummary.Text.Length<30)throw new Exception("Coverage view");
  coverage.Hide();if(!IsReady)throw new Exception("Widoki modelu");
  Locate(((A)rows[0])[0].ToString());if(map.index!=0)throw new Exception("Wybór okna");
  for(int j=0;j<5;j++){Page(j);if(!pages[j].Visible)throw new Exception("Panel "+j);}
 }
}
partial class Tray {
 void SelfTest(){
  Opacity=0;ShowInTaskbar=false;Show();PerformLayout();
  var data=Query("view",0,0,120);if(((A)data["trace"]).Count==0)throw new Exception("Historia");
  for(int j=0;j<labels9.Length;j++){OpenPage(j);PerformLayout();if(!pages[j].Visible||pages[j].ClientSize.Width<500||pages[j].ClientSize.Height<185)throw new Exception("Widok "+j);}
  studio.TestIntegrated();CheckArena();care.Verify();CheckInspector(data);BenchmarkHunter();CheckHunter(ReadBatch(120));CheckCases();OpenPage(0);
  if(Application.OpenForms.Count!=1 || nav.Count!=labels9.Length || pages.Count(x=>x.Visible)!=1)throw new Exception("Powielony interfejs");
  foreach(var n in new[]{13,14,15,16,HunterPage,10,0}){OpenPage(n);PerformLayout();if(Application.OpenForms.Count!=1||current!=n||!pages[n].Visible)throw new Exception("Nawigacja");}
  if(plots.Any(x=>x.Width<100||x.Height<90))throw new Exception("Wykresy");
  Hide();
 }
}
