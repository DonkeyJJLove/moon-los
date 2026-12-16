using System;
using System.IO;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Windows.Forms;
using System.Collections.Generic;
using System.Linq;
using System.Runtime.InteropServices;
using A=System.Collections.ArrayList;

static class Skin {
 public static Color Paper,Card,Ink,Muted,Accent,Selected,Line,Warn,Bad,Hover,ActionInk;
 public static bool Dark,Contrast;
 public static string Family="Segoe UI";
 static Skin(){
  using(var f=new Font("Segoe UI Variable Text",10))if(f.Name.StartsWith("Segoe UI Variable"))Family=f.Name;
  Set("Systemowy");
 }
 [DllImport("dwmapi.dll")]static extern int DwmSetWindowAttribute(IntPtr h,int id,ref int value,int size);
 public static void Chrome(Form f){
  try{int v=Dark?1:0;DwmSetWindowAttribute(f.Handle,20,ref v,4);}catch(DllNotFoundException){}
 }
 public static GraphicsPath Round(Rectangle r,int radius){
  var p=new GraphicsPath();int v=radius*2;
  p.AddArc(r.Left,r.Top,v,v,180,90);p.AddArc(r.Right-v,r.Top,v,v,270,90);
  p.AddArc(r.Right-v,r.Bottom-v,v,v,0,90);p.AddArc(r.Left,r.Bottom-v,v,v,90,90);p.CloseFigure();return p;
 }
 static Color C(string value){return ColorTranslator.FromHtml("#"+value);}
 public static void Set(string option){
  bool dark=false;
  try{dark=Convert.ToInt32(Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize","AppsUseLightTheme",1))==0;}catch{}
  Dark=option=="Ciemny"||option=="Systemowy"&&dark;Contrast=SystemInformation.HighContrast||option=="Kontrastowy";
  if(Contrast){
   Paper=Card=SystemColors.Window;Ink=Muted=Warn=Bad=Line=SystemColors.WindowText;
   Accent=SystemColors.HotTrack;Selected=Hover=SystemColors.Control;ActionInk=SystemColors.HighlightText;return;
  }
  Paper=C(Dark?"171B20":"F3F5F8");Card=C(Dark?"222830":"FFFFFF");Ink=C(Dark?"F2F5F8":"18232E");
  Muted=C(Dark?"B8C6D1":"536476");Accent=C(Dark?"64DDD0":"006B64");ActionInk=C(Dark?"112426":"FFFFFF");
  Selected=C(Dark?"203F43":"D9EFEB");Hover=C(Dark?"324249":"E6EDEF");Line=C(Dark?"526372":"B8C8D1");
  Warn=C(Dark?"FFD088":"8B4F00");Bad=C(Dark?"FFAAAA":"AF2538");
 }
 static void ComboItem(object sender,DrawItemEventArgs e){
  ComboBox combo=(ComboBox)sender;
  bool selected=(e.State&DrawItemState.Selected)!=0;
  using(var brush=new SolidBrush(selected?Selected:Card))e.Graphics.FillRectangle(brush,e.Bounds);
  string value=e.Index>=0&&e.Index<combo.Items.Count?combo.Items[e.Index].ToString():combo.Text;
  TextRenderer.DrawText(e.Graphics,value,combo.Font,Rectangle.Inflate(e.Bounds,-4,0),Ink,TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
  e.DrawFocusRectangle();
 }
 static void Header(object sender,DrawListViewColumnHeaderEventArgs e){
  using(var b=new SolidBrush(Paper))e.Graphics.FillRectangle(b,e.Bounds);
  var r=Rectangle.Inflate(e.Bounds,-5,0);
  TextRenderer.DrawText(e.Graphics,e.Header.Text,((ListView)sender).Font,r,Muted,TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis|TextFormatFlags.NoPrefix);
 }
 // The native control may send a lone DrawItem on hover. Only DrawSubItem
 // owns pixels, including the background of column zero.
 static void Cell(object sender,DrawListViewSubItemEventArgs e){
  var list=(ListView)sender;
  var r=e.Bounds;
  if(e.ColumnIndex==0)r.Width=Math.Min(r.Width,e.Header.Width);
  if(r.Width<2||r.Height<2)return;
  bool active=e.Item.Selected;
  using(var b=new SolidBrush(active?Selected:Card))e.Graphics.FillRectangle(b,r);
  if(active&&e.ColumnIndex==0)
   using(var b=new SolidBrush(Accent))e.Graphics.FillRectangle(b,r.Left,r.Top+5,3,r.Height-10);
  var text=Rectangle.Inflate(r,-6,-2);
  if(text.Width>0)TextRenderer.DrawText(e.Graphics,e.SubItem.Text,list.Font,text,
   active?Ink:e.Item.ForeColor,TextFormatFlags.NoPrefix|TextFormatFlags.SingleLine|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
  if(active&&e.Item.Focused&&list.Focused&&e.ColumnIndex==0)
   ControlPaint.DrawFocusRectangle(e.Graphics,Rectangle.Inflate(r,-3,-3),Ink,Selected);
 }
 public static void Apply(Control c){
  var b=c as Button;var l=c as ListView;
  bool field=c is TextBoxBase||c is ListControl||c is NumericUpDown||c is TreeView;
  if(c is Form||c is UserControl||c is SplitContainer||c is Map||c is FlowLayoutPanel)c.BackColor=Paper;
  else if(field||l!=null||c is TabPage||c is Trend||c is Notice||c is MenuStrip)c.BackColor=Card;
  else if(c is Panel)c.BackColor=c.Name=="sidebar"||c.Name=="panel"?Card:Paper;
  if(!(c is SplitContainer))c.ForeColor=Ink;
  if(c.Name=="sidebar")c.BackColor=Card;
  if(c is Label){c.BackColor=Color.Transparent;}
  if(c is SplitterPanel)c.BackColor=Card;
  if(b!=null){
   bool primary=b.Name=="primary";
   b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;
   b.BackColor=primary?Accent:Card;b.ForeColor=primary?ActionInk:Ink;
   b.FlatAppearance.MouseOverBackColor=primary?ControlPaint.Dark(Accent,.08f):Hover;
   b.FlatAppearance.MouseDownBackColor=primary?Accent:Selected;
   b.MinimumSize=new Size(32,32);b.Cursor=Cursors.Hand;
   b.AccessibleName=b.Text.Trim();
  }
  if(c is ComboBox){
   var combo=(ComboBox)c;combo.FlatStyle=FlatStyle.Flat;combo.DrawMode=DrawMode.OwnerDrawFixed;combo.ItemHeight=25;
   combo.DrawItem-=ComboItem;combo.DrawItem+=ComboItem;
  }
  if(c is TextBoxBase)((TextBoxBase)c).BorderStyle=((TextBoxBase)c).ReadOnly?BorderStyle.None:BorderStyle.FixedSingle;
  if(l!=null){
   l.BorderStyle=BorderStyle.None;
   if(l.SmallImageList==null){
    var icons=new ImageList{ImageSize=new Size(1,34)};l.SmallImageList=icons;
    l.Disposed+=(s,e)=>icons.Dispose();
   }
   l.OwnerDraw=l.View==View.Details&&!l.CheckBoxes&&!Contrast;
   l.DrawSubItem-=Cell;l.DrawSubItem+=Cell;
   l.DrawColumnHeader-=Header;l.DrawColumnHeader+=Header;
   if(l is DetailTable)((DetailTable)l).FitHeader();
   if(l.Columns.Count>0)l.AccessibleName=String.Join(", ",l.Columns.Cast<ColumnHeader>().Take(3).Select(h=>h.Text));
   foreach(ListViewItem item in l.Items)item.ForeColor=Ink;
  }
  if(c is MenuStrip)foreach(ToolStripItem v in ((MenuStrip)c).Items){v.ForeColor=Ink;v.BackColor=Card;}
  if(c is Trend){var t=(Trend)c;t.ink=t.metric==3?Warn:t.metric==6?Bad:Accent;}
  if(c is Panel||c is UserControl||c is Form||c is TabControl||c is SplitContainer)foreach(Control child in c.Controls)Apply(child);
  c.Invalidate();
 }
}

partial class Tray {
 Panel rail,brand,surface;
 FlowLayoutPanel routes;
 Button back,menuButton,collapse;
 readonly ToolTip navigationTip=new ToolTip();
 bool small,pinnedRail,compactRows,goingBack;
 class Visit {
  public int page,range,state,scroll;
  public string search,filter,key,run;
  public Control focus;
 }
 readonly Stack<Visit> backstack=new Stack<Visit>();
 void Keep(){
  if(goingBack||section==null||current<0||current>=pages.Count)return;
  var v=new Visit{page=current,range=period.SelectedIndex,search=search.Text,filter=findCase.Text,state=stateFilter.SelectedIndex,
   scroll=-routes.AutoScrollPosition.Y,key=activeId,run=batch==null?"":batch.run,focus=ActiveControl};
  backstack.Push(v);
  if(backstack.Count>64){var recent=backstack.Take(48).Reverse().ToArray();backstack.Clear();foreach(var z in recent)backstack.Push(z);}
  if(back!=null)back.Enabled=true;
 }
 void Back(){
  if(route!=null){ReturnAnalysis();return;}
  if(drawer.Visible){Dismiss();return;}
  if(studio!=null&&current==10&&studio.CloseLayer())return;
  if(backstack.Count==0)return;
  var v=backstack.Pop();goingBack=true;
  try{
   if(v.range>=0)period.SelectedIndex=v.range;
   search.Text=v.search;
   if(v.page==14){
    Remember();rebuilding=true;findCase.Text=v.filter;stateFilter.SelectedIndex=v.state;rebuilding=false;
    chosen=batch==null||batch.run!=v.run?null:AllCases(batch).FirstOrDefault(s=>CaseKey(batch.run,s)==v.key);
    requireChoice=chosen==null&&!String.IsNullOrEmpty(v.key);
   }
   OpenPage(v.page);routes.AutoScrollPosition=new Point(0,v.scroll);
   if(v.focus!=null&&v.focus.CanFocus)v.focus.Focus();
  }finally{goingBack=false;back.Enabled=backstack.Count>0;}
 }
 void Theme(string option){
  SuspendLayout();Skin.Set(option);
  foreach(var link in arenaLinks.Values)link.Parent.Hide();
  bg=Skin.Paper;fg=Skin.Ink;card=Skin.Card;muted=Skin.Muted;aqua=Skin.Accent;gold=Skin.Warn;
  Notice.mint=Skin.Accent;Notice.amber=Skin.Warn;Notice.red=Skin.Bad;Notice.ink=Skin.Paper;
  Skin.Apply(this);Skin.Chrome(this);studio.Palette();care.Palette();
  if(icon.ContextMenuStrip!=null){
   icon.ContextMenuStrip.BackColor=Skin.Card;icon.ContextMenuStrip.ForeColor=Skin.Ink;
  }
  if(batch!=null)PaintNotice(notice,batch);
  LayoutRail();routes.BackColor=Skin.Card;section.ForeColor=Skin.Ink;status.ForeColor=Skin.Muted;back.AccessibleName="Wstecz";collapse.AccessibleName="Nawigacja";ResumeLayout(true);
 }
 static readonly string[] glyphs={"⌂","≡","▤","◉","◇","✚","⚙","↺","▥","◷","⌘","✎","⇄","ⓘ","⚑","◫","?","◎"};
 void LayoutRail(){
  if(rail==null||nav.Count==0)return;
  small=!pinnedRail&&surface.ClientSize.Width<1280;
  rail.Width=small?80:232;brand.Height=small?58:86;
  foreach(Control c in brand.Controls)c.Visible=!small||c is PictureBox;
  foreach(Control c in routes.Controls)if(c is Label){c.Visible=!small;c.ForeColor=Skin.Muted;}
  for(int j=0;j<nav.Count;j++){
   var b=nav[j];b.Width=small?46:198;b.Height=compactRows?32:38;
   b.TextAlign=small?ContentAlignment.MiddleCenter:ContentAlignment.MiddleLeft;
   b.Text=(current==j?"▏":" ")+glyphs[j]+(small?"":"    "+labels9[j]);
   b.AccessibleName=labels9[j]+(current==j?", wybrano":"");
   b.BackColor=current==j?Skin.Selected:Skin.Card;b.ForeColor=current==j?Skin.Accent:Skin.Ink;
  }
 }
 void RefreshActive(){
  if(testing)return;
  Poll();RefreshNotices();UpdateData("view");studio.Reload();care.RefreshLog();
 }
 void More(){
  var menu=new ContextMenuStrip();
  menu.Items.Add("Security (UAC) • włącz lub wyłącz",null,(s,e)=>Permission());
  menu.Items.Add("Mapa modelu     Ctrl+3",null,(s,e)=>OpenPage(10));
  if(arenaLinks.ContainsKey(current)){int target=current==10?6:7;menu.Items.Add(arenaLinks[current].Text,null,(s,e)=>{OpenPage(ArenaPage);arenaTabs.SelectedIndex=target;});}
  menu.Items.Add("Wstrzymaj pomiar",null,(s,e)=>StopMonitor()).Enabled=CanPause();
  menu.Items.Add("Uruchom wszystko",null,(s,e)=>StartMonitor()).Enabled=CanStart();
  menu.Items.Add(new ToolStripSeparator());
  var themes=new ToolStripMenuItem("Wygląd");
  foreach(string label in new[]{"Systemowy","Jasny","Ciemny","Kontrastowy"}){
   string option=label;themes.DropDownItems.Add(label,null,(s,e)=>Theme(option));
  }
  themes.DropDownItems.Add("Zmień gęstość",null,(s,e)=>{
   compactRows=!compactRows;LayoutRail();
   foreach(var list in tables.Values.Concat(studio.Inspectors()).Concat(care.Inspectors()).Concat(arenaLists).Concat(new[]{queue}))
    if(list.SmallImageList!=null)list.SmallImageList.ImageSize=new Size(1,compactRows?24:34);
  });
  menu.Items.Add(themes);
  menu.Items.Add("Podręcznik     F1",null,(s,e)=>HelpHere());
  menu.Items.Add("Ukryj w zasobniku",null,(s,e)=>Hide());
  menu.Items.Add(new ToolStripSeparator());
  menu.Items.Add("Zakończ wszystko…",null,(s,e)=>Shutdown(true));
  menu.Closed+=(s,e)=>BeginInvoke((Action)(()=>menu.Dispose()));
  menu.Show(menuButton,new Point(0,menuButton.Height));
 }
 void HelpHere(){
  int origin=current;OpenPage(16);care.HelpFor(labels9[origin]);
 }
 void CommandBar(FlowLayoutPanel bar){
  period.AccessibleName="Zakres historii";
  ButtonFor(bar,"Odśwież",RefreshActive);bar.Controls[bar.Controls.Count-1].Name="primary";
  ButtonFor(bar,"Więcej  ▾",More);menuButton=(Button)bar.Controls[bar.Controls.Count-1];
  ButtonFor(bar,"←",Back);back=(Button)bar.Controls[bar.Controls.Count-1];bar.Controls.SetChildIndex(back,0);back.Enabled=false;
  ButtonFor(bar,"☰",()=>{pinnedRail=small;LayoutRail();if(!small&&!pinnedRail){rail.Visible=!rail.Visible;}else rail.Visible=true;});
  collapse=(Button)bar.Controls[bar.Controls.Count-1];bar.Controls.SetChildIndex(collapse,0);
  surface.Resize+=(s,e)=>{if(!IsDisposed&&small!=(surface.ClientSize.Width<1280&&!pinnedRail))LayoutRail();};
  bar.Resize+=(s,e)=>{if(access!=null){access.Visible=bar.Width>830;if(access.Visible)access.Width=Math.Max(215,bar.Width-522);}};
  foreach(Button b in bar.Controls.OfType<Button>()){b.AutoSize=false;b.Width=b==collapse||b==back?42:99;b.Height=36;}
 }
}
partial class Studio {
 public bool CloseLayer(){
  if(coverage.Visible){coverage.Hide();return true;}if(webView.Visible){webView.Hide();return true;}
  if(tree.Visible){tree.Hide();map.Show();return true;}return false;
 }
 public void Palette(){bg=Skin.Paper;fg=Skin.Ink;card=Skin.Card;muted=Skin.Muted;accent=Skin.Accent;gold=Skin.Warn;}
}
partial class Care {
 public void Palette(){bg=Skin.Paper;card=Skin.Card;mint=Skin.Accent;gold=Skin.Warn;Skin.Apply(this);}
}

// Preserve native selection, UIA and keyboard handling. Draw the closed field
// as well as the dropdown, including when the client is printed off-screen.
class Picker:ComboBox {
 public Picker(){
  SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.ResizeRedraw,true);
  SelectedIndexChanged+=(s,e)=>Invalidate();
 }
 protected override void OnPaint(PaintEventArgs e){
  if(DropDownStyle!=ComboBoxStyle.DropDownList){base.OnPaint(e);return;}
  var g=e.Graphics;g.Clear(Skin.Card);
  var r=ClientRectangle;r.Width--;r.Height--;
  using(var p=new Pen(Focused?Skin.Accent:Skin.Line,Focused?2:1))g.DrawLine(p,0,r.Bottom,r.Right,r.Bottom);
  TextRenderer.DrawText(g,Text,Font,new Rectangle(7,1,Math.Max(1,Width-32),Height-3),Enabled?Skin.Ink:Skin.Muted,
    TextFormatFlags.NoPrefix|TextFormatFlags.VerticalCenter|TextFormatFlags.EndEllipsis);
  int y=Height/2;
  using(var pen=new Pen(Skin.Ink,1.3f))g.DrawLines(pen,new[]{new Point(Width-20,y-2),new Point(Width-16,y+2),new Point(Width-12,y-2)});
 }
}
// Keep native header hit testing and column resizing. A native header paints
// the uncovered area after the final column with the system background.
sealed class DetailTable:ListView {
 bool fitting;
 int minimum;
 public DetailTable(){DoubleBuffered=true;}
 public void FitHeader(){
  if(Columns.Count==0)return;
  if(minimum==0)minimum=Columns[Columns.Count-1].Width;
  Fit();
 }
 void Fit(){
  if(fitting||minimum<=0||!IsHandleCreated||IsDisposed||Columns.Count==0||ClientSize.Width<=0)return;
  fitting=true;
  try{
   int last=Columns.Count-1,available=ClientSize.Width;
   for(int i=0;i<last;i++)available-=Columns[i].Width;
   int width=Math.Max(minimum,available);
   if(Columns[last].Width!=width)Columns[last].Width=width;
  }finally{fitting=false;}
 }
 protected override void OnHandleCreated(EventArgs e){base.OnHandleCreated(e);Fit();}
 protected override void WndProc(ref Message m){
  const int DeleteItem=0x1008,DeleteAll=0x1009;
  if(fitting||(m.Msg!=DeleteItem&&m.Msg!=DeleteAll)){base.WndProc(ref m);return;}
  // When the scrollbar disappears, let the native control finish updating
  // its scroll position before a column resize triggers another layout.
  fitting=true;
  try{base.WndProc(ref m);}finally{fitting=false;}
  Fit();
 }
 protected override void OnClientSizeChanged(EventArgs e){base.OnClientSizeChanged(e);Fit();}
 protected override void OnColumnWidthChanged(ColumnWidthChangedEventArgs e){
  base.OnColumnWidthChanged(e);
  if(fitting||minimum==0||e.ColumnIndex<0||e.ColumnIndex>=Columns.Count)return;
  if(e.ColumnIndex==Columns.Count-1)minimum=Math.Max(1,Columns[e.ColumnIndex].Width);
  Fit();
 }
}
class SheetTabs:TabControl {
 public SheetTabs(){
  SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.ResizeRedraw,true);
  Multiline=true;SizeMode=TabSizeMode.Normal;
  Padding=new Point(14,9);
  SelectedIndexChanged+=(s,e)=>Invalidate();
  GotFocus+=(s,e)=>Invalidate();LostFocus+=(s,e)=>Invalidate();
 }
 protected override void OnPaint(PaintEventArgs e){
  var g=e.Graphics;g.Clear(Skin.Card);
  for(int j=0;j<TabCount;j++){
   var r=GetTabRect(j);
   if(j==SelectedIndex)using(var pen=new Pen(Skin.Accent,3))g.DrawLine(pen,r.Left+9,r.Bottom-3,r.Right-9,r.Bottom-3);
   TextRenderer.DrawText(g,TabPages[j].Text,Font,r,j==SelectedIndex?Skin.Accent:Skin.Ink,
     TextFormatFlags.HorizontalCenter|TextFormatFlags.VerticalCenter|TextFormatFlags.NoPrefix|TextFormatFlags.SingleLine);
   if(Focused&&j==SelectedIndex)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(r,-4,-4),Skin.Ink,Skin.Card);
  }
 }
}
