using System.Reflection;
[assembly: AssemblyTitle("MOON ŁOŚ")]
[assembly: AssemblyProduct("MOON ŁOŚ")]
[assembly: AssemblyVersion("16.0.13.0")]
[assembly: AssemblyFileVersion("16.0.13.0")]

// The window and runtime diagnostics use the assembly's release, not copied literals.
static class ReleaseInfo {
 public static int Major {get{return typeof(ReleaseInfo).Assembly.GetName().Version.Major;}}
 public static string Title(string page){return "MOON ŁOŚ  ·  "+page+"  ·  "+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(3)+" DEV";}
 public static string WindowTitle {get{return Title("Pulpit");}}
}
