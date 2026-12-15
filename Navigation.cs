using System;
using System.Drawing;
using System.Windows.Forms;
using System.Linq;
partial class Tray {
 Care care;
 Label section;
 bool testing;
 readonly string[] labels9={"Pulpit","Dzienniki Windows","Okna obserwacji","Agenci AI","Niezmienniki","Mitygacje","Zakres działań","Historia zasad","Kanały 72 h","Adaptacja","Mapa modelu","Edytor reguł","Porównanie","Diagnostyka","Alerty","Symulacja alertu AI","Podręcznik","Zero-Day Hunter","ARENA WWW"};
 Panel BuildNavigation(){
  var side=new Panel{Dock=DockStyle.Left,Width=231,BackColor=card};
  var brand=new Panel{Dock=DockStyle.Top,Height=88};
  var pic=new PictureBox{Bounds=new Rectangle(10,11,67,65),Image=new Icon(FileAt("Los.ico"),256,256).ToBitmap(),SizeMode=PictureBoxSizeMode.Zoom};
  brand.Controls.Add(pic);
  brand.Controls.Add(new Label{Text="MOON ŁOŚ",Location=new Point(81,18),AutoSize=true,Font=new Font("Segoe UI",15,FontStyle.Bold)});
  brand.Controls.Add(new Label{Text="Mam ucho do logów",Location=new Point(83,51),AutoSize=true,Font=new Font("Segoe UI",9),ForeColor=gold});
  var list=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,AutoScroll=true,WrapContents=false,Padding=new Padding(8,0,8,8)};
  for(int j=0;j<labels9.Length;j++){
   int i=j;var b=new Button{Text="   "+labels9[j],Width=192,Height=32,Margin=new Padding(1),TextAlign=ContentAlignment.MiddleLeft,Font=new Font("Segoe UI",10),Cursor=Cursors.Hand,FlatStyle=FlatStyle.Flat,ForeColor=fg,BackColor=card};
   b.FlatAppearance.BorderSize=0;b.FlatAppearance.MouseOverBackColor=Color.FromArgb(34,66,87);
   b.Click+=(s,e)=>OpenPage(i);nav.Add(b);
   var p=new Panel{Dock=DockStyle.Fill,Visible=false};pages.Add(p);main.Controls.Add(p);
  }
  Action<string,int[]> group=(title,ids)=>{
   list.Controls.Add(new Label{Text="   "+title,Font=new Font("Segoe UI",8,FontStyle.Bold),ForeColor=Color.FromArgb(137,170,191),Width=190,Height=26,TextAlign=ContentAlignment.MiddleLeft,Margin=new Padding(0,5,0,0)});
   foreach(int i in ids)list.Controls.Add(nav[i]);
  };
  group("OBSERWACJA",new[]{0,14,17,18,1,2,8,9});
  group("AGENCI I ZASADY",new[]{3,5,6,7});
  group("MODELOWANIE",new[]{4,10,11,12,15});
  group("SYSTEM",new[]{13,16});
  side.Controls.Add(list);side.Controls.Add(brand);return side;
 }
 void GoTo(int i){ToggleView();OpenPage(i);}
 void BindKeys(){
  KeyPreview=true;
  KeyDown+=(s,e)=>{
   if(e.KeyCode==Keys.Escape&&drawer.Visible)Dismiss();else if(e.KeyCode==Keys.F1)OpenPage(16);
   else if(e.KeyCode==Keys.F8)OpenPage(13);
   else if(e.KeyCode==Keys.F5){Poll();RefreshNotices();UpdateData("view");studio.Reload();care.RefreshLog();}
   else if(e.Control&&e.KeyCode==Keys.D1)OpenPage(0);
   else if(e.Control&&e.KeyCode==Keys.D2)OpenPage(14);
   else if(e.Control&&e.KeyCode==Keys.D3)OpenPage(10);
   else return;
   e.Handled=true;e.SuppressKeyPress=true;
  };
 }
}
