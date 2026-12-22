using System.Collections.Frozen;
using System.Net.Mime;
using System.Reflection;

namespace PalworldRandomizer.WebWindow;

/// <summary>
/// Opens the page, its scripts and its files from the resources of the assembly of a host.
/// </summary>
/// <param name="assembly">The assembly of the host.</param>
public sealed class PageFiles(Assembly assembly) {
    /// <summary>
    /// The type of the content of each kind of file that the page loads, by the file's extension.
    /// </summary>
    private static readonly FrozenDictionary<string, string> _contentTypes = new Dictionary<string, string> {
        [".html"] = MediaTypeNames.Text.Html,
        [".js"] = MediaTypeNames.Text.JavaScript,
        [".css"] = MediaTypeNames.Text.Css,
        [".woff2"] = MediaTypeNames.Font.Woff2,
        [".ttf"] = MediaTypeNames.Font.Ttf,
        [".png"] = MediaTypeNames.Image.Png,
        [".ico"] = MediaTypeNames.Image.Icon,
    }.ToFrozenDictionary();

    /// <summary>
    /// The resource that the path of <paramref name="address"/> names, or an empty plain text, which the page takes for
    /// no script, style sheet, font or picture, when no resource has that name.
    /// </summary>
    public PageFile Open(Uri address) {
        string name = address.AbsolutePath.TrimStart('/');
        return new(assembly.GetManifestResourceStream(name) ?? Stream.Null,
            _contentTypes.GetValueOrDefault(Path.GetExtension(name), MediaTypeNames.Text.Plain));
    }
}