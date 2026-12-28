using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;

namespace CSharpTests;

/// <summary>
/// A DXT5 texture of blocks that each have one opacity in all of their pixels. Its first block of all is black, and the
/// blue of each later one is stronger, so that a test can tell the blocks apart.
/// </summary>
internal sealed class SymbolTexture : UTexture2D {
    /// <summary>The number of pixels in a row and in a column of a block.</summary>
    public const int Side = 4;

    /// <summary>
    /// Makes a texture whose blocks have the <paramref name="opacities"/>, row by row, with as many in a row as given.
    /// </summary>
    public SymbolTexture(int blocksPerRow, params byte[] opacities) {
        byte[] data = [.. opacities.SelectMany((opacity, place) => Block(opacity, (byte)place))];
        Format = EPixelFormat.PF_DXT5;
        PlatformData.Mips = [new(new FByteArrayData(data), blocksPerRow * Side,
            opacities.Length / blocksPerRow * Side, 1)];
    }

    /// <summary>
    /// The bytes of a block: both alphas, the choice of the first one for each pixel, both colors, of which blue has
    /// the lowest bits, and the choice of the first one for each pixel.
    /// </summary>
    private static IEnumerable<byte> Block(byte opacity, byte blue) =>
        [opacity, opacity, .. new byte[6], blue, 0, blue, 0, .. new byte[4]];
}