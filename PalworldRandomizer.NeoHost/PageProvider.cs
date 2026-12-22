using NeoAstra;
using PalworldRandomizer.WebWindow;

namespace PalworldRandomizer.NeoHost;

/// <summary>
/// Answers the requests of the page from the resources of the host, inside the process.
/// </summary>
/// <param name="files">The files of the page.</param>
internal sealed class PageProvider(PageFiles files) : INeoResourceProvider {
    /// <inheritdoc/>
    public NeoResourceResponse GetResponse(NeoResourceRequest request) {
        PageFile file = files.Open(request.Uri);
        using Stream content = file.Content;
        byte[] bytes = new byte[content.Length];
        content.ReadExactly(bytes);
        return NeoResourceResponse.FromBytes(bytes, file.ContentType);
    }
}
