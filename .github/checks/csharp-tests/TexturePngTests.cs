using NUnit.Framework;
using PalworldRandomizer.Core.Serializer;
using SkiaSharp;

namespace CSharpTests;

/// <summary>
/// Tests of the PNG files that the app makes of the game's textures. SkiaSharp reads them.
/// </summary>
public sealed class TexturePngTests {
    /// <summary>
    /// The PNG file has the size of the texture and every pixel with its color and its transparency, also the color of
    /// a fully transparent one. Nearly all icons of the game have 128 by 128 pixels, and the largest has 512 by 512.
    /// The smallest texture ends within its last blocks.
    /// </summary>
    /// <param name="width">The width of the texture in pixels.</param>
    /// <param name="height">The height of the texture in pixels.</param>
    [TestCase(128, 128)]
    [TestCase(512, 512)]
    [TestCase(6, 5)]
    public void PngHoldsEveryPixelOfTheTexture(int width, int height) {
        MadeUpTexture texture = new(width, height);
        using var png = SKData.CreateCopy(TexturePng.Encode(texture));
        using var codec = SKCodec.Create(png);
        Assert.That(codec, Is.Not.Null, "SkiaSharp finds no picture in the file.");
        Assert.That(codec.EncodedFormat, Is.EqualTo(SKEncodedImageFormat.Png));
        Assert.That(codec.Info.Size, Is.EqualTo(new SKSizeI(width, height)));
        SKImageInfo layout = new(width, height, SKColorType.Rgba8888, SKAlphaType.Unpremul);
        Assert.That(codec.GetPixels(layout, out byte[] pixels), Is.EqualTo(SKCodecResult.Success));
        Assert.That(pixels, Is.EqualTo(texture.Pixels));
    }
}