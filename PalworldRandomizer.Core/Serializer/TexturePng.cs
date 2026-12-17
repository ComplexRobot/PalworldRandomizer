using System.IO;
using AssetRipper.TextureDecoder.Bc;
using AssetRipper.TextureDecoder.Rgb.Formats;
using CUE4Parse.UE4.Assets.Exports.Texture;
using SkiaSharp;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Turns a texture of the game into the bytes of a PNG file.
/// </summary>
public static class TexturePng {
    /// <summary>The quality passed to SkiaSharp's PNG encoder.</summary>
    private const int _quality = 100;

    /// <summary>
    /// Decodes the mip that <see cref="UTexture.GetFirstMip"/> returns for <paramref name="texture"/> and encodes its
    /// pixels as a PNG file. Throws when the texture is not DXT5 or that mip is missing.
    /// </summary>
    public static byte[] Encode(UTexture texture) {
        if (texture.Format != EPixelFormat.PF_DXT5) {
            throw new NotSupportedException($"The texture '{texture.Name}' has the format {texture.Format}.");
        }

        FTexture2DMipMap mip = texture.GetFirstMip()
            ?? throw new InvalidDataException($"The texture '{texture.Name}' has no mip.");
        Bc3.Decompress<ColorRGBA<byte>, byte>(mip.BulkData!.Data, mip.SizeX, mip.SizeY, out byte[] pixels);
        SKImageInfo layout = new(mip.SizeX, mip.SizeY, SKColorType.Rgba8888, SKAlphaType.Unpremul);
        using var image = SKImage.FromPixelCopy(layout, pixels);
        using SKData png = image.Encode(SKEncodedImageFormat.Png, _quality);
        return png.ToArray();
    }
}