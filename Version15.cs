using System.Reflection;
[assembly: AssemblyTitle("MOON ŁOŚ")]
[assembly: AssemblyProduct("MOON ŁOŚ")]
[assembly: AssemblyVersion("15.1.0.0")]
[assembly: AssemblyFileVersion("15.1.0.0")]

// The window and runtime diagnostics use the assembly's release, not copied literals.
static class ReleaseInfo {
 public static int Major {get{return typeof(ReleaseInfo).Assembly.GetName().Version.Major;}}
 public static string WindowTitle {get{return "MOON ŁOŚ   •   Centrum obserwacji i modelowania   •   "+typeof(ReleaseInfo).Assembly.GetName().Version.ToString(2);}}
}
