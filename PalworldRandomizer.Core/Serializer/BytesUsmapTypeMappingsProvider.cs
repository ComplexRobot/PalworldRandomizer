using CUE4Parse.MappingsProvider.Usmap;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Type mappings parsed from the bytes of a mapping file.
/// </summary>
public sealed class BytesUsmapTypeMappingsProvider : UsmapTypeMappingsProvider {
    /// <summary>
    /// Parses <paramref name="bytes"/> as a mapping file. Throws
    /// <see cref="CUE4Parse.UE4.Exceptions.ParserException"/> for bytes that are no mapping file.
    /// </summary>
    public BytesUsmapTypeMappingsProvider(byte[] bytes) => Load(bytes);

    /// <summary>
    /// Does nothing: the bytes were parsed when the provider was built.
    /// </summary>
    public override void Reload() { }
}