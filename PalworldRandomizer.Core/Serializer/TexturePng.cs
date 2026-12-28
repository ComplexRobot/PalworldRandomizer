using System.IO;
using AssetRipper.TextureDecoder.Bc;
using AssetRipper.TextureDecoder.Rgb.Formats;
using CUE4Parse.UE4.Assets.Exports.Texture;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Turns a texture of the game into the bytes of a PNG file.
/// </summary>
public static class TexturePng {
    /// <summary>
    /// Decodes the mip that <see cref="UTexture.GetFirstMip"/> returns for <paramref name="texture"/> and encodes its
    /// pixels as a PNG file. Throws <see cref="InvalidDataException"/> when the texture is not DXT5 or that mip is
    /// missing.
    /// </summary>
    public static byte[] Encode(UTexture texture) {
        if (texture.Format != EPixelFormat.PF_DXT5) {
            throw new InvalidDataException($"The texture '{texture.Name}' has the format {texture.Format}.");
        }

        FTexture2DMipMap mip = texture.GetFirstMip()
            ?? throw new InvalidDataException($"The texture '{texture.Name}' has no mip.");
        Bc3.Decompress<ColorRGBA<byte>, byte>(mip.BulkData!.Data, mip.SizeX, mip.SizeY, out byte[] pixels);
        return PngFile.Encode(pixels, mip.SizeX, mip.SizeY);
    }
}