using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Collections.Generic;
using System.Linq;
using System.Windows.Forms;

class Map:Panel {
 public Engine model;
 public int index,selected;
 public Action<int> pick;
 public bool pathOnly;
 public int scale=100;
 public bool fit=true;
 readonly Dictionary<int,Rectangle> boxes=new Dictionary<int,Rectangle>();
 readonly Dictionary<int,int> columns=new Dictionary<int,int>();
 readonly HashSet<int> upstream=new HashSet<int>(),downstream=new HashSet<int>();
 bool arranging,drag;
 Point origin;
 public Map(){
  DoubleBuffered=true;AutoScroll=true;Dock=DockStyle.Fill;
  SetStyle(ControlStyles.Selectable,true);TabStop=true;AccessibleRole=AccessibleRole.Diagram;
  AccessibleName="Mapa zależności";AccessibleDescription="Strzałki zmieniają węzeł. Enter otwiera ścieżkę. Użyj listy Drzewo, aby odczytać wszystkie zależności.";
 }
 public void Zoom(int relative){
  fit=relative==0;
  scale=fit||relative==100?100:Math.Max(100,Math.Min(200,scale+relative));
  Arrange();Reveal();
 }
 protected override void OnResize(EventArgs e){base.OnResize(e);if(boxes!=null)Arrange();}
 public void Arrange(){
  if(arranging||model==null)return;
  arranging=true;
  try{
   boxes.Clear();columns.Clear();upstream.Clear();downstream.Clear();
   selected=Math.Max(0,Math.Min(selected,model.rules.Count-1));
   upstream.Add(selected);downstream.Add(selected);
   for(int j=selected;j>=0;j--)if(upstream.Contains(j))upstream.UnionWith(model.rules[j].Inputs);
   for(int j=selected+1;j<model.rules.Count;j++)if(model.rules[j].Inputs.Any(downstream.Contains))downstream.Add(j);
   var layers=Enumerable.Range(0,model.rules.Count).Where(k=>!pathOnly||upstream.Contains(k)||downstream.Contains(k))
    .GroupBy(k=>model.depth[k]).OrderBy(g=>g.Key).ToList();
   int spacing=Math.Max(32,Font.Height*2),full=Math.Max(0,ClientSize.Width-44);
   int ideal=Math.Max(166,model.rules.Max(q=>Math.Min(265,TextRenderer.MeasureText(q.Name,Font).Width+44)));
   int w=fit?Math.Max(164,Math.Min(ideal+84,(full+spacing)/layers.Count-spacing)):ideal*scale/100;
   int h=Math.Max(56,Font.Height*2+20)*(fit?100:scale)/100;
   int maxRows=layers.Max(g=>g.Count());
   if(fit)h=Math.Max(32,Math.Min(h,(ClientSize.Height-66)/maxRows-6));
   int available=Math.Max(ClientSize.Height-60,maxRows*(h+6));
   int spread=Math.Min(132,Math.Max(spacing,(full-layers.Count*w)/Math.Max(1,layers.Count-1)));
   int width=layers.Count*w+(layers.Count-1)*spread, left=Math.Max(16,(full-width)/2);
   var centers=new Dictionary<int,int>();
   foreach(var layer in layers){
    int x=left+columns.Count*(w+spread);
    columns[layer.Key]=x;
    var ordered=layer.OrderBy(k=>model.rules[k].Inputs.Where(centers.ContainsKey).Select(i=>centers[i]).DefaultIfEmpty(0).Average()).ThenBy(k=>k).ToArray();
    int step=Math.Min(h+Math.Max(16,h/2),available/ordered.Length);
    int top=44+(available-step*ordered.Length)/2;
    for(int j=0;j<ordered.Length;j++){
     int k=ordered[j],y=top+j*step;
     boxes[k]=new Rectangle(x,y,w,h);centers[k]=y+h/2;
    }
   }
   AutoScrollMinSize=new Size(left+width+16,boxes.Values.Max(b=>b.Bottom)+16);
   AccessibleName="Graf zależności • "+Engine.Key(selected)+" "+model.rules[selected].Name;
  }finally{arranging=false;Invalidate();}
 }
 void Reveal(){
  Rectangle r;if(!boxes.TryGetValue(selected,out r))return;
  var v=new Rectangle(-AutoScrollPosition.X,-AutoScrollPosition.Y,ClientSize.Width,ClientSize.Height);
  if(!v.Contains(r))AutoScrollPosition=new Point(Math.Max(0,r.Left-v.Width/3),Math.Max(0,r.Top-v.Height/3));
 }
 protected override bool IsInputKey(Keys k){
  return new[]{Keys.Left,Keys.Right,Keys.Home,Keys.End,Keys.Up,Keys.Down,Keys.Enter}.Contains(k)||base.IsInputKey(k);
 }
 protected override void OnKeyDown(KeyEventArgs e){
  base.OnKeyDown(e);if(model==null)return;
  var order=boxes.Keys.OrderBy(i=>boxes[i].X).ThenBy(i=>boxes[i].Y).ToList();
  int n=order.IndexOf(selected);
  switch(e.KeyCode){
   case Keys.Home:n=0;break;
   case Keys.End:n=order.Count-1;break;
   case Keys.Left:case Keys.Up:n--;break;
   case Keys.Right:case Keys.Down:n++;break;
   case Keys.Enter:pathOnly=!pathOnly;break;
   default:return;
  }
  e.SuppressKeyPress=true;if(order.Count>0)pick(order[Math.Min(order.Count-1,Math.Max(0,n))]);Reveal();
 }
 protected override void OnMouseDown(MouseEventArgs e){
  base.OnMouseDown(e);Focus();
  foreach(var b in boxes)if(b.Value.Contains(e.X-AutoScrollPosition.X,e.Y-AutoScrollPosition.Y)){pick(b.Key);return;}
  origin=new Point(e.X-AutoScrollPosition.X,e.Y-AutoScrollPosition.Y);drag=Capture=true;Cursor=Cursors.SizeAll;
 }
 protected override void OnMouseMove(MouseEventArgs e){base.OnMouseMove(e);if(drag)AutoScrollPosition=new Point(origin.X-e.X,origin.Y-e.Y);}
 protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);drag=Capture=false;Cursor=Cursors.Default;}
 protected override void OnPaint(PaintEventArgs e){
  base.OnPaint(e);var g=e.Graphics;
  if(model==null||index<0||index>=model.val.Count){TextRenderer.DrawText(g,"Wybierz dostępne okno, aby zobaczyć zależności.",Font,new Point(20,25),Skin.Muted);return;}
  g.TranslateTransform(AutoScrollPosition.X,AutoScrollPosition.Y);g.SmoothingMode=SmoothingMode.AntiAlias;
  using(var muted=new SolidBrush(Skin.Muted))
  foreach(var col in columns)g.DrawString(col.Key==0?"ŹRÓDŁA":col.Key==1?"WARUNKI":"META  "+(col.Key-1),Font,muted,col.Value,10);
  foreach(bool hot in new[]{false,true})foreach(var b in boxes)foreach(int i in model.rules[b.Key].Inputs){
   if(!boxes.ContainsKey(i))continue;
   bool up=upstream.Contains(b.Key),down=downstream.Contains(i);
   if((up||down)!=hot)continue;
   var a=boxes[i];var r=b.Value;
   using(var pen=new Pen(hot?Skin.Accent:Skin.Line,hot?2:1)){
    if(down)pen.DashStyle=DashStyle.Dash;
    pen.EndCap=LineCap.ArrowAnchor;
    int y=a.Top+a.Height/2,z=r.Top+r.Height/2;
    if(r.Left-a.Right<=134){
     int c=(r.Left-a.Right)/2;g.DrawBezier(pen,a.Right,y,a.Right+c,y,r.Left-c,z,r.Left,z);
    }else{
     int via=32+(b.Key%3)*3;
     g.DrawLines(pen,new[]{new Point(a.Right,y),new Point(a.Right+12,y),new Point(a.Right+12,via),new Point(r.Left-14,via),new Point(r.Left-14,z),new Point(r.Left,z)});
    }
   }
  }
  using(var bold=new Font(Font,FontStyle.Bold))
  using(var format=new StringFormat{Trimming=StringTrimming.EllipsisCharacter,FormatFlags=StringFormatFlags.NoWrap})
  foreach(var b in boxes){
   int k=b.Key,v=model.val[index][k];var r=b.Value;
   Color ink=v<0?Skin.Warn:v==0?Skin.Bad:Skin.Accent;
   using(var card=Skin.Round(r,9))using(var brush=new SolidBrush(k==selected?Skin.Selected:Skin.Card))
   using(var border=new Pen(k==selected?Skin.Accent:Skin.Line,k==selected?2:1)){
    g.FillPath(brush,card);g.DrawPath(border,card);
   }
   if(r.Height<2*Font.Height+8){
    using(var brush=new SolidBrush(ink))g.DrawString((v<0?"?":v==0?"×":"✓")+" "+Engine.Key(k),Font,brush,r.X+6,r.Y+(r.Height-Font.Height)/2);
    using(var brush=new SolidBrush(Skin.Ink))g.DrawString(model.rules[k].Name,Font,brush,new RectangleF(r.X+53,r.Y+(r.Height-Font.Height)/2,r.Width-58,Font.Height+3),format);
    if(k==selected&&Focused)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(r,-4,-4),Skin.Ink,Skin.Card);
    continue;
   }
   using(var brush=new SolidBrush(ink)){
    string flag=v<0?"?":v==0?"×":"✓";
    g.DrawString(flag+"  "+Engine.Key(k)+"   "+Engine.States[v+1],Font,brush,new RectangleF(r.X+10,r.Y+3,r.Width-17,Font.Height+3),format);
   }
   using(var brush=new SolidBrush(Skin.Ink))g.DrawString(model.rules[k].Name,bold,brush,new RectangleF(r.X+10,r.Bottom-Font.Height-4,r.Width-16,Font.Height+4),format);
   if(k==selected&&Focused)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(r,-4,-4),Skin.Ink,Skin.Card);
  }
 }
}
