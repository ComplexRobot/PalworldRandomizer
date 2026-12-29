using System.IO;
using AssetRipper.TextureDecoder.Bc;
using AssetRipper.TextureDecoder.Rgb.Formats;
using CUE4Parse.UE4.Assets.Exports.Texture;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Turns a texture of the game into the bytes of a PNG file.
/// </summary>
public static class TexturePng {
    /// <summary>The number of bytes of a pixel: its red, green, blue and alpha.</summary>
    private const int _pixelBytes = 4;

    /// <summary>
    /// The highest opacity in a picture divided by this number is the lowest one of a visible pixel. Half of it is
    /// enough to leave out the faint glow around a symbol.
    /// </summary>
    private const int _visibleDivisor = 2;

    /// <summary>
    /// Decodes the mip that <see cref="UTexture.GetFirstMip"/> returns for <paramref name="texture"/> and encodes its
    /// pixels as a PNG file. Throws <see cref="InvalidDataException"/> when the texture is not DXT5 or that mip is
    /// missing.
    /// </summary>
    public static byte[] Encode(UTexture texture) {
        FTexture2DMipMap mip = Decode(texture, out byte[] pixels);
        return PngFile.Encode(pixels, mip.SizeX, mip.SizeY);
    }

    /// <summary>
    /// Does the same as <see cref="Encode"/> with the smallest part of the picture that holds each pixel with at least
    /// half the opacity of the most opaque one, so that empty edges and a faint glow around a symbol are left out.
    /// </summary>
    public static byte[] EncodeVisible(UTexture texture) {
        FTexture2DMipMap mip = Decode(texture, out byte[] pixels);
        int width = mip.SizeX;
        int mostOpaque = Enumerable.Range(0, width * mip.SizeY).Max(Opacity);
        int[] visible = [.. Enumerable.Range(0, width * mip.SizeY)
            .Where(pixel => _visibleDivisor * Opacity(pixel) >= mostOpaque)];
        int left = visible.Min(pixel => pixel % width);
        int right = visible.Max(pixel => pixel % width) + 1;
        int top = visible[0] / width;
        int bottom = visible[^1] / width + 1;
        byte[] part = [.. Enumerable.Range(top, bottom - top).SelectMany(row => pixels
            .Skip((row * width + left) * _pixelBytes).Take((right - left) * _pixelBytes))];
        return PngFile.Encode(part, right - left, bottom - top);

        int Opacity(int pixel) => pixels[(pixel + 1) * _pixelBytes - 1];
    }

    /// <summary>
    /// Decodes the mip that <see cref="UTexture.GetFirstMip"/> returns for <paramref name="texture"/> into
    /// <paramref name="pixels"/> and returns that mip. Throws like <see cref="Encode"/>.
    /// </summary>
    private static FTexture2DMipMap Decode(UTexture texture, out byte[] pixels) {
        if (texture.Format != EPixelFormat.PF_DXT5) {
            throw new InvalidDataException($"The texture '{texture.Name}' has the format {texture.Format}.");
        }

        FTexture2DMipMap mip = texture.GetFirstMip()
            ?? throw new InvalidDataException($"The texture '{texture.Name}' has no mip.");
        Bc3.Decompress<ColorRGBA<byte>, byte>(mip.BulkData!.Data, mip.SizeX, mip.SizeY, out pixels);
        return mip;
    }
}