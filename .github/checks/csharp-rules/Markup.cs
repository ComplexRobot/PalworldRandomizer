global using MarkupReference = (string Location, Microsoft.CodeAnalysis.Compilation Compilation,
    System.Collections.Generic.IReadOnlyList<Microsoft.CodeAnalysis.ISymbol> Symbols);
using System.Text.RegularExpressions;
using System.Xml;
using System.Xml.Linq;
using Microsoft.CodeAnalysis;

/// <summary>
/// The references of Avalonia markup to the code, read with the XML parser and resolved in the compilation of a
/// project that compiles the markup. Markup reaches a namespace of the code through a prefix declared as
/// "using:Namespace" or "clr-namespace:Namespace". Each such declaration is a reference, and so is each name of an
/// element or attribute in such a namespace, the full type name of x:Class, and each "prefix:Type",
/// "prefix:Type.Member" or "prefix|Type" with such a prefix in the value of an attribute or the text of an element, as
/// in x:DataType, x:Static, x:Type, TargetType and Selector. Names in Avalonia's URL namespaces and the XAML
/// directives resolve through Avalonia's own assemblies and are no reference of this kind.
/// </summary>
internal static class Markup {
    /// <summary>
    /// The start of a namespace declaration that names a namespace of the code.
    /// </summary>
    private const string _usingStart = "using:";

    /// <summary>
    /// The start of a namespace declaration that names a namespace of the code and may name its assembly after it.
    /// </summary>
    private const string _clrNamespaceStart = "clr-namespace:";

    /// <summary>
    /// The suffix of the type of a markup extension, which its name in markup may leave out.
    /// </summary>
    private const string _extensionSuffix = "Extension";

    /// <summary>
    /// The extensions of the files that hold markup.
    /// </summary>
    private static readonly string[] _extensions = [".axaml", ".xaml"];

    /// <summary>
    /// The directive x:Class, whose value is the full name of the type of the markup's code.
    /// </summary>
    private static readonly XName _classDirective = XName.Get("Class", "http://schemas.microsoft.com/winfx/2006/xaml");

    /// <summary>
    /// A prefixed type name in a value: the prefix, a colon or a bar, the type and an optional member after a dot,
    /// where no part of another name comes before the prefix.
    /// </summary>
    private static readonly Regex _prefixedName =
        new(@"(?<![\w.:|-])(?<prefix>[A-Za-z_][\w-]*)[:|](?<type>[A-Za-z_]\w*)(?:\.(?<member>[A-Za-z_]\w*))?");

    /// <summary>
    /// True when the path names a file that holds markup.
    /// </summary>
    public static bool IsMarkup(string path) =>
        _extensions.Any(extension => path.EndsWith(extension, StringComparison.Ordinal));

    /// <summary>
    /// Each reference of the markup file at <paramref name="path"/>, relative to the root of the repo, as
    /// "file(line): text", with the namespace, types and members it resolves to in <paramref name="compilation"/>. A
    /// reference that resolves to nothing has no symbols.
    /// </summary>
    public static IEnumerable<MarkupReference> References(string path, Compilation compilation) =>
        XDocument.Load(path, LoadOptions.SetLineInfo).Descendants()
            .SelectMany(element => InElement(element, compilation))
            .Select(found => ($"{path}({found.Line}): {found.Text}", compilation, found.Symbols));

    /// <summary>
    /// The references in the element's name, its attributes and its text, each with its line and text.
    /// </summary>
    private static IEnumerable<(int Line, string Text, IReadOnlyList<ISymbol> Symbols)> InElement(XElement element,
        Compilation compilation) {
        List<XAttribute> attributes = [.. element.Attributes()];
        return [
            .. attributes.Where(attribute => attribute.IsNamespaceDeclaration)
                .Where(attribute => ClrNamespace(attribute.Value) != null)
                .Select(attribute => (Line(attribute), $"xmlns:{attribute.Name.LocalName}=\"{attribute.Value}\"",
                    NamespaceSymbols(compilation, ClrNamespace(attribute.Value)!))),
            .. InName(element, element, element.Name, compilation),
            .. attributes.Where(attribute => !attribute.IsNamespaceDeclaration)
                .SelectMany(attribute => InName(element, attribute, attribute.Name, compilation)
                    .Concat(InValue(element, attribute, attribute.Value, compilation))),
            .. attributes.Where(attribute => attribute.Name == _classDirective)
                .Select(attribute => (Line(attribute), $"{Prefixed(element, attribute.Name)}=\"{attribute.Value}\"",
                    ClassSymbols(compilation, attribute.Value))),
            .. element.Nodes().OfType<XText>().SelectMany(text => InValue(element, text, text.Value, compilation)),
        ];
    }

    /// <summary>
    /// The reference that the name of an element or attribute makes when its namespace is one of the code, as
    /// "Type" or "Type.Member" in that namespace. None for a name in another namespace.
    /// </summary>
    private static IEnumerable<(int Line, string Text, IReadOnlyList<ISymbol> Symbols)> InName(XElement element,
        XObject holder, XName name, Compilation compilation) {
        string? space = ClrNamespace(name.NamespaceName);
        string[] parts = name.LocalName.Split('.', 2);
        return space == null
            ? []
            : [(Line(holder), Prefixed(element, name),
                TypeSymbols(compilation, space, parts[0], parts.ElementAtOrDefault(1)))];
    }

    /// <summary>
    /// The references that the prefixed type names in a value make, where the prefix declares a namespace of the
    /// code in the scope of <paramref name="element"/>.
    /// </summary>
    private static IEnumerable<(int Line, string Text, IReadOnlyList<ISymbol> Symbols)> InValue(XElement element,
        XObject holder, string value, Compilation compilation) => _prefixedName.Matches(value)
        .Select(match => (Match: match,
            Space: ClrNamespace(element.GetNamespaceOfPrefix(match.Groups["prefix"].Value)?.NamespaceName ?? "")))
        .Where(found => found.Space != null)
        .Select(found => (Line(holder), found.Match.Value, TypeSymbols(compilation, found.Space!,
            found.Match.Groups["type"].Value, found.Match.Groups["member"] is { Success: true } member
                ? member.Value
                : null)));

    /// <summary>
    /// The namespace of the code that a namespace declaration names, or none when it names no namespace of the code.
    /// </summary>
    private static string? ClrNamespace(string declaration) =>
        declaration.StartsWith(_usingStart, StringComparison.Ordinal) ? declaration[_usingStart.Length..]
        : declaration.StartsWith(_clrNamespaceStart, StringComparison.Ordinal)
            ? declaration[_clrNamespaceStart.Length..].Split(';')[0]
            : null;

    /// <summary>
    /// The namespace of the compilation with the full name, merged over all its assemblies, as a list of one, or an
    /// empty list when the compilation has no such namespace.
    /// </summary>
    private static IReadOnlyList<ISymbol> NamespaceSymbols(Compilation compilation, string fullName) =>
        [.. new[] { Namespace(compilation, fullName) }.OfType<ISymbol>()];

    /// <summary>
    /// The types with the name in the namespace of the compilation, or those with the suffix of a markup extension
    /// when none has the name itself, each followed by its members named <paramref name="member"/> when one is given.
    /// </summary>
    private static IReadOnlyList<ISymbol> TypeSymbols(Compilation compilation, string space, string name,
        string? member) {
        INamespaceSymbol? found = Namespace(compilation, space);
        List<INamedTypeSymbol> named = [.. TypesNamed(found, name)];
        List<INamedTypeSymbol> types = named.Count > 0 ? named : [.. TypesNamed(found, name + _extensionSuffix)];
        return [.. types.SelectMany(type => MembersNamed(type, member).Prepend(type))];
    }

    /// <summary>
    /// The type that the full name of x:Class names in the compilation, as a list of one, or an empty list when the
    /// compilation has no type of that name.
    /// </summary>
    private static IReadOnlyList<ISymbol> ClassSymbols(Compilation compilation, string fullName) =>
        [.. new[] { compilation.GetTypeByMetadataName(fullName) }.OfType<ISymbol>()];

    /// <summary>
    /// The types of the namespace with the name, of any number of type parameters. None for no namespace.
    /// </summary>
    private static IEnumerable<INamedTypeSymbol> TypesNamed(INamespaceSymbol? space, string name) =>
        space == null ? [] : space.GetTypeMembers(name);

    /// <summary>
    /// The members of the type with the name, of the type itself and not of its base types. None for no name.
    /// </summary>
    private static IEnumerable<ISymbol> MembersNamed(INamedTypeSymbol type, string? name) =>
        name == null ? [] : type.GetMembers(name);

    /// <summary>
    /// The namespace of the compilation with the full name, merged over all its assemblies, or none.
    /// </summary>
    private static INamespaceSymbol? Namespace(Compilation compilation, string fullName) => fullName.Split('.')
        .Aggregate<string, INamespaceSymbol?>(compilation.GlobalNamespace,
            (outer, name) => outer?.GetNamespaceMembers().FirstOrDefault(inner => inner.Name == name));

    /// <summary>
    /// The name as the markup writes it, with the prefix that <paramref name="element"/> has for its namespace.
    /// </summary>
    private static string Prefixed(XElement element, XName name) =>
        element.GetPrefixOfNamespace(name.Namespace) is { } prefix ? $"{prefix}:{name.LocalName}" : name.LocalName;

    /// <summary>
    /// The line of the markup that a node or attribute starts on, counted from 1.
    /// </summary>
    private static int Line(XObject node) => ((IXmlLineInfo)node).LineNumber;
}