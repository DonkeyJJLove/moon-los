using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Collections.Generic;
using System.Linq;
using System.Windows.Forms;
class Map:Panel {
 public Engine model;public int index,selected;public Action<int> pick;
 Dictionary<int,Rectangle> boxes=new Dictionary<int,Rectangle>();
 public Map(){DoubleBuffered=true;AutoScroll=true;Dock=DockStyle.Fill;Cursor=Cursors.Hand;}
 public void Arrange(){
  boxes.Clear();int height=0,width=0;
  if(model!=null)for(int col=0;col<=model.depth.Max();col++){
   int row=0;for(int k=0;k<model.depth.Length;k++)if(model.depth[k]==col){
    var r=new Rectangle(12+col*194,38+row++*47,156,40);boxes[k]=r;width=Math.Max(width,r.Right);height=Math.Max(height,r.Bottom);
   }
  }
  AutoScrollMinSize=new Size(width+15,height+12);Invalidate();
 }
 protected override void OnMouseDown(MouseEventArgs e){base.OnMouseDown(e);foreach(var b in boxes)if(b.Value.Contains(e.X-AutoScrollPosition.X,e.Y-AutoScrollPosition.Y)){pick(b.Key);break;}}
 protected override void OnPaint(PaintEventArgs e){
  base.OnPaint(e);if(model==null||model.val.Count==0)return;
  var g=e.Graphics;g.TranslateTransform(AutoScrollPosition.X,AutoScrollPosition.Y);g.SmoothingMode=SmoothingMode.AntiAlias;
  var path=new HashSet<int>{selected};
  for(int j=selected;j>=0;j--)if(path.Contains(j))foreach(int i in model.rules[j].Inputs)path.Add(i);
  for(int d=0;d<=model.depth.Max();d++)g.DrawString(d==0?"ŹRÓDŁA":d==1?"NIEZMIENNIKI":"META   /   "+(d-1),Font,Brushes.LightSteelBlue,13+194*d,8);
  foreach(bool hot in new[]{false,true})foreach(var b in boxes)foreach(int i in model.rules[b.Key].Inputs){
   if(path.Contains(b.Key)!=hot)continue;
   var a=boxes[i];var r=b.Value;
   using(var pen=new Pen(hot?Color.Turquoise:Color.FromArgb(56,83,106),hot?2:1)){
    pen.EndCap=LineCap.ArrowAnchor;
    int y=a.Top+20,z=r.Top+20;
    if(r.Left-a.Right<80)g.DrawBezier(pen,a.Right,y,a.Right+22,y,r.Left-22,z,r.Left,z);
    else{int via=29+(b.Key%4)*2;g.DrawLines(pen,new[]{new Point(a.Right,y),new Point(a.Right+10,y),new Point(a.Right+10,via),new Point(r.Left-12,via),new Point(r.Left-12,z),new Point(r.Left,z)});}
   }
  }
  foreach(var b in boxes){
   int k=b.Key,v=model.val[index][k];var r=b.Value;
   Color ink=v<0?Color.FromArgb(255,195,102):v==0?Color.LightCoral:Color.Turquoise;
   using(var brush=new SolidBrush(k==selected?Color.FromArgb(47,77,102):Color.FromArgb(23,42,61)))g.FillRectangle(brush,r);
   using(var pen=new Pen(ink,3))g.DrawLine(pen,r.X+1,r.Y,r.X+1,r.Bottom);
   if(k==selected)g.DrawRectangle(Pens.White,r);
   using(var brush=new SolidBrush(ink))g.DrawString(Engine.Key(k)+"   "+Engine.States[v+1],Font,brush,r.X+6,r.Y+1);
   g.DrawString(model.rules[k].Name,Font,Brushes.White,new RectangleF(r.X+6,r.Y+19,148,19),new StringFormat{Trimming=StringTrimming.EllipsisCharacter,FormatFlags=StringFormatFlags.NoWrap});
  }
 }
}
