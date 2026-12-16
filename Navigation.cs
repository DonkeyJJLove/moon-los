using System;
using System.Drawing;
using System.Windows.Forms;
using System.Linq;
partial class Tray {
 Care care;
 Label section;
 bool testing;
 readonly string[] labels9={"Pulpit","Dzienniki Windows","Okna obserwacji","Agenci AI","Niezmienniki","Mitygacje","Zakres działań","Historia zasad","Kanały 72 h","Adaptacja","Mapa modelu","Edytor reguł","Porównanie","Diagnostyka","Alerty","ARENA WWW","Podręcznik","Zero-Day Hunter"};
 Panel BuildNavigation(){
  var side=rail=new Panel{Name="sidebar",Dock=DockStyle.Left,Width=231,BackColor=card};
  brand=new Panel{Name="sidebar",Dock=DockStyle.Top,Height=88};
  var pic=new PictureBox{Bounds=new Rectangle(14,10,46,46),Image=new Icon(FileAt("Los.ico"),256,256).ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom};
  brand.Controls.Add(pic);
  brand.Controls.Add(new Label{Text="MOON ŁOŚ",Location=new Point(71,12),AutoSize=true,Font=new Font("Segoe UI",15,FontStyle.Bold)});
  brand.Controls.Add(new Label{Text="Centrum obserwacji",Location=new Point(73,42),AutoSize=true,Font=new Font("Segoe UI",9),ForeColor=gold});
  var list=routes=new FlowLayoutPanel{Name="sidebar",Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,AutoScroll=true,WrapContents=false,Padding=new Padding(8,0,8,8)};
  for(int j=0;j<labels9.Length;j++){
   int i=j;var b=new Button{Text="   "+labels9[j],Width=192,Height=32,Margin=new Padding(1),TextAlign=ContentAlignment.MiddleLeft,Font=new Font("Segoe UI",10),Cursor=Cursors.Hand,FlatStyle=FlatStyle.Flat,ForeColor=fg,BackColor=card};
   b.FlatAppearance.BorderSize=0;b.FlatAppearance.MouseOverBackColor=Color.FromArgb(34,66,87);
   navigationTip.SetToolTip(b,labels9[i]);b.Click+=(s,e)=>{OpenPage(i);if(pinnedRail&&ClientSize.Width<900){pinnedRail=false;LayoutRail();}};nav.Add(b);
   var p=new Panel{Dock=DockStyle.Fill,Visible=false};pages.Add(p);main.Controls.Add(p);
  }
  Action<string,int[]> group=(title,ids)=>{
   list.Controls.Add(new Label{Text="   "+title,Font=new Font("Segoe UI",8,FontStyle.Bold),ForeColor=Color.FromArgb(137,170,191),Width=190,Height=26,TextAlign=ContentAlignment.MiddleLeft,Margin=new Padding(0,5,0,0)});
   foreach(int i in ids)list.Controls.Add(nav[i]);
  };
  group("OBSERWACJA",new[]{0,14,17,15,1,2,8,9});
  group("AGENCI I ZASADY",new[]{3,5,6,7});
  group("MODELOWANIE",new[]{4,10,11,12});
  group("SYSTEM",new[]{13,16});
  side.Controls.Add(list);side.Controls.Add(brand);return side;
 }
 void GoTo(int i){ToggleView();OpenPage(i);}
 void BindKeys(){
  KeyPreview=true;
  KeyDown+=(s,e)=>{
   if(e.Alt&&e.KeyCode==Keys.Left)Back();else if(e.KeyCode==Keys.Escape&&route!=null)WorkEscape();else if(e.KeyCode==Keys.Escape&&drawer.Visible)Dismiss();else if(e.KeyCode==Keys.Escape&&current==10)studio.CloseLayer();else if(e.KeyCode==Keys.F1)HelpHere();
   else if(e.KeyCode==Keys.F8)OpenPage(13);
   else if(e.KeyCode==Keys.F5)RefreshActive();
   else if(e.Control&&e.KeyCode==Keys.D1)OpenPage(0);
   else if(e.Control&&e.KeyCode==Keys.D2)OpenPage(14);
   else if(e.Control&&e.KeyCode==Keys.D3)OpenPage(10);
   else return;
   e.Handled=true;e.SuppressKeyPress=true;
  };
 }
}
