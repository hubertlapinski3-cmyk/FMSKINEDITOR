// RT1: members of the grid-composition types, read from the game's interop assembly. args: <interop dir> <core dir> <type simple names...>
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Loader;

string dir = args[0], core = args[1];
var filterArg = args.FirstOrDefault(a => a.StartsWith("--filter="));
var filter = filterArg == null ? null : new System.Text.RegularExpressions.Regex(filterArg.Substring(9));
args = args.Where(a => !a.StartsWith("--filter=")).ToArray();
AssemblyLoadContext.Default.Resolving += (ctx, name) =>
{
    foreach (string d in new[] { dir, core }) { string p = Path.Combine(d, name.Name + ".dll"); if (File.Exists(p)) return ctx.LoadFromAssemblyPath(p); }
    return null;
};
foreach (string f in Directory.GetFiles(dir, "*.dll"))
{
    Assembly asm;
    try { asm = AssemblyLoadContext.Default.LoadFromAssemblyPath(f); } catch { continue; }
    Type[] types;
    try { types = asm.GetTypes(); } catch (ReflectionTypeLoadException e) { types = e.Types.Where(t => t != null).ToArray(); } catch { continue; }
    foreach (var t in types.Where(t => args.Skip(2).Contains(t.Name)))
    {
        Console.WriteLine("== " + t.FullName + " [" + Path.GetFileName(f) + "] : " + t.BaseType?.FullName);
        const BindingFlags all = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly;
        foreach (var fi in t.GetFields(all).Where(q => filter == null || filter.IsMatch(q.Name)).OrderBy(x => x.Name)) Console.WriteLine("  field " + fi.FieldType.Name + " " + fi.Name);
        foreach (var p in t.GetProperties(all).Where(x => filter == null || filter.IsMatch(x.Name)).OrderBy(x => x.Name)) Console.WriteLine("  prop " + p.PropertyType.ToString() + " " + p.Name + (p.CanWrite ? " {get;set;}" : " {get;}") + (p.GetMethod != null && p.GetMethod.IsStatic ? " static" : ""));
        foreach (var m in t.GetMethods(all).Where(m => (filter == null || filter.IsMatch(m.Name)) && !m.Name.StartsWith("get_") && !m.Name.StartsWith("set_") && !m.Name.StartsWith("add_") && !m.Name.StartsWith("remove_") && !m.Name.Contains("<") && !m.Name.StartsWith("NativeMethodInfoPtr")).OrderBy(x => x.Name))
            Console.WriteLine("  method " + (m.IsStatic ? "static " : "") + m.ReturnType.ToString() + " " + m.Name + "(" + string.Join(", ", m.GetParameters().Select(p => p.ParameterType.ToString() + " " + p.Name)) + ")");
    }
}
