using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;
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

    /// <summary>
    /// The visible part of a symbol leaves out its empty edge and a glow around it with less than half of its opacity.
    /// It keeps a hole in the symbol, and a corner that only one block reaches.
    /// </summary>
    [Test]
    public void TheVisiblePartHasNoEmptyEdge() {
        SymbolTexture texture = new(5,
            0, 40, 40, 0, 0,
            0, 90, 200, 40, 0,
            0, 180, 0, 160, 0,
            0, 40, 100, 90, 0,
            0, 0, 0, 0, 0);
        using var part = SKBitmap.Decode(TexturePng.EncodeVisible(texture));
        using var whole = SKBitmap.Decode(TexturePng.Encode(texture));
        SKRectI visible = new(MadeUpTexture.Side, MadeUpTexture.Side, 4 * MadeUpTexture.Side, 4 * MadeUpTexture.Side);
        Assert.That(part.Info.Size, Is.EqualTo(visible.Size));
        Assert.That(PixelsOf(part, SKRectI.Create(visible.Size)), Is.EqualTo(PixelsOf(whole, visible)));
    }

    /// <summary>
    /// A picture without an empty edge stays whole, also when nothing of it is fully opaque.
    /// </summary>
    [TestCase((byte)255)]
    [TestCase((byte)60)]
    [TestCase((byte)0)]
    public void APictureWithoutAnEdgeStaysWhole(byte opacity) {
        SymbolTexture texture = new(2, opacity, opacity);
        Assert.That(TexturePng.EncodeVisible(texture), Is.EqualTo(TexturePng.Encode(texture)));
    }

    /// <summary>
    /// The pixels of the <paramref name="part"/> of the <paramref name="picture"/>, row by row.
    /// </summary>
    private static IEnumerable<SKColor> PixelsOf(SKBitmap picture, SKRectI part) =>
        from row in Enumerable.Range(part.Top, part.Height)
        from column in Enumerable.Range(part.Left, part.Width)
        select picture.GetPixel(column, row);

    /// <summary>
    /// A DXT5 texture of blocks that each have one opacity in all of their pixels. Its first block of all is black, and
    /// the blue of each later one is stronger, so that a test can tell the blocks apart.
    /// </summary>
    private sealed class SymbolTexture : UTexture2D {
        /// <summary>
        /// Makes a texture whose blocks have the <paramref name="opacities"/>, row by row, with as many in a row as
        /// given.
        /// </summary>
        public SymbolTexture(int blocksPerRow, params byte[] opacities) {
            byte[] data = [.. opacities.SelectMany((opacity, place) => Block(opacity, (byte)place))];
            Format = EPixelFormat.PF_DXT5;
            PlatformData.Mips = [new(new FByteArrayData(data), blocksPerRow * MadeUpTexture.Side,
                opacities.Length / blocksPerRow * MadeUpTexture.Side, 1)];
        }

        /// <summary>
        /// The bytes of a block: both alphas, the choice of the first one for each pixel, both colors, of which blue
        /// has the lowest bits, and the choice of the first one for each pixel.
        /// </summary>
        private static IEnumerable<byte> Block(byte opacity, byte blue) =>
            [opacity, opacity, .. new byte[6], blue, 0, blue, 0, .. new byte[4]];
    }
}