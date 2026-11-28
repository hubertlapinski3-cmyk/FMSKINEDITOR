// R4 step 3: signatures of the methods that handle a row being chosen, read from the game's interop assembly (generated from the
// same il2cpp metadata). args: <interop dir> <core dir>. Prints TYPE<TAB>SIGNATURE for every method (declared on the type) whose
// name contains Row, Item, Choose, Select, Click, Submit, Confirm, Commit or OnValue, minus accessors and compiler lambdas.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Loader;
using System.Text.RegularExpressions;

string dir = args[0], core = args[1];
AssemblyLoadContext.Default.Resolving += (ctx, name) =>
{
    foreach (string d in new[] { dir, core }) { string p = Path.Combine(d, name.Name + ".dll"); if (File.Exists(p)) return ctx.LoadFromAssemblyPath(p); }
    return null;
};
var keys = new Regex("Row|Item|Choose|Select|Click|Submit|Confirm|Commit|OnValue", RegexOptions.IgnoreCase);
var accessor = new Regex("^(get_|set_|add_|remove_)");
var targets = new[] { ("SI.Bindable.dll", "SI.Bindable.SIDropdown"), ("SI.Bindable.dll", "SI.Bindable.DropdownRow"), ("SI.Bindable.dll", "SI.Bindable.StreamedDropdownList"),
    ("SI.Bindable.dll", "SI.Bindable.StreamedObjectList"), ("SI.Bindable.dll", "SI.Bindable.StreamedListView"), ("SI.Bindable.dll", "SI.Bindable.DiggableVisualElement"),
    ("SI.UI.dll", "SI.UI.DiggableVisualElementBase"), ("SI.UI.dll", "SI.UI.NavigatableVisualElement") };
foreach (var (file, typeName) in targets)
{
    var asm = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir, file));
    Type[] types;
    try { types = asm.GetTypes(); } catch (ReflectionTypeLoadException e) { types = e.Types.Where(t => t != null).ToArray(); }
    var t = types.First(x => x.FullName == typeName);
    int accessors = 0;
    foreach (var m in t.GetMethods(BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly).OrderBy(x => x.Name))
    {
        if (!keys.IsMatch(m.Name)) continue;
        if (accessor.IsMatch(m.Name) || m.Name.Contains("<")) { accessors++; continue; }
        string ps = string.Join(", ", m.GetParameters().Select(p => (p.ParameterType.IsByRef ? "ref " : "") + p.ParameterType.Name.TrimEnd('&') + " " + p.Name));
        Console.WriteLine(typeName + "\t" + (m.IsStatic ? "static " : "") + (m.IsPublic ? "" : "non-public ") + m.ReturnType.Name + " " + m.Name + "(" + ps + ")");
    }
    Console.WriteLine(typeName + "\t#accessors/lambdas matching, not listed: " + accessors);
}
