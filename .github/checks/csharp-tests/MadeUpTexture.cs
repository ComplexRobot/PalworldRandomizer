using CUE4Parse.UE4.Assets.Exports.Texture;
using CUE4Parse.UE4.Assets.Objects;

namespace CSharpTests;

/// <summary>
/// A DXT5 texture of random blocks, which are the same in every run. Each block has pixels of two random colors: those
/// of the first are fully transparent, and those of the second have a random transparency.
/// </summary>
internal sealed class MadeUpTexture : UTexture2D {
    /// <summary>The number of pixels in a row and in a column of a block.</summary>
    private const int _side = 4;

    /// <summary>The seed of the random blocks.</summary>
    private const int _seed = 593;

    /// <summary>
    /// The pixels that the texture shows, row by row, each as the bytes of its red, green, blue and alpha.
    /// </summary>
    public IReadOnlyList<byte> Pixels { get; }

    /// <summary>
    /// Makes a texture with one mip of the width and height given in pixels. The mip ends within its last blocks when
    /// these are no multiples of a block's, as in the smallest mips of a texture.
    /// </summary>
    public MadeUpTexture(int width, int height) {
        Random random = new(_seed);
        int blocksPerRow = BlockCount(width);
        Block[] blocks = [.. Enumerable.Range(0, blocksPerRow * BlockCount(height)).Select(_ => new Block(random))];
        IEnumerable<byte> pixels =
            from row in Enumerable.Range(0, height)
            from column in Enumerable.Range(0, width)
            from channel in blocks[row / _side * blocksPerRow + column / _side].Pixel(row % _side, column % _side)
            select channel;
        byte[] data = [.. blocks.SelectMany(block => block.Bytes)];
        Pixels = [.. pixels];
        Format = EPixelFormat.PF_DXT5;
        PlatformData.Mips = [new(new FByteArrayData(data), width, height, 1)];
    }

    /// <summary>
    /// The number of blocks that cover the number of pixels in one direction.
    /// </summary>
    private static int BlockCount(int pixelCount) => (pixelCount + _side - 1) / _side;

    /// <summary>
    /// A block with pixels of two random colors.
    /// </summary>
    /// <param name="random">The source of the colors, of the transparency and of the color of each pixel.</param>
    private sealed class Block(Random random) {
        /// <summary>The number of values that 16 bits can hold.</summary>
        private const int _shortValues = ushort.MaxValue + 1;

        /// <summary>The alpha of each color.</summary>
        private readonly byte[] _alphas = [byte.MinValue, (byte)random.Next(byte.MaxValue + 1)];

        /// <summary>Each color, with red in the upper 5 bits, green in the next 6 and blue in the lower 5.</summary>
        private readonly ushort[] _colors = [(ushort)random.Next(_shortValues), (ushort)random.Next(_shortValues)];

        /// <summary>One bit for each pixel, row by row from the lowest, which is set for the second color.</summary>
        private readonly int _choices = random.Next(_shortValues);

        /// <summary>
        /// The block as a texture holds it: both alphas, 3 bits for each pixel that choose one of them, both colors,
        /// and 2 bits for each pixel that choose one of those.
        /// </summary>
        public byte[] Bytes => [
            .. _alphas, .. BitConverter.GetBytes(Choices(3))[..6], .. BitConverter.GetBytes(_colors[0]),
            .. BitConverter.GetBytes(_colors[1]), .. BitConverter.GetBytes((uint)Choices(2)),
        ];

        /// <summary>
        /// The red, green, blue and alpha of the pixel.
        /// </summary>
        public byte[] Pixel(int row, int column) {
            int choice = Choice(row * _side + column);
            int color = _colors[choice];
            return [Widen(color, 11, 5), Widen(color, 5, 6), Widen(color, 0, 5), _alphas[choice]];
        }

        /// <summary>
        /// The channel of <paramref name="color"/> that has <paramref name="bitCount"/> bits from
        /// <paramref name="lowestBit"/> on, as a channel of 8 bits.
        /// </summary>
        private static byte Widen(int color, int lowestBit, int bitCount) {
            int highest = (1 << bitCount) - 1;
            int channel = color >> lowestBit & highest;
            return (byte)Math.Round((double)channel * byte.MaxValue / highest);
        }

        /// <summary>
        /// 1 when the pixel has the second color, and otherwise 0.
        /// </summary>
        private int Choice(int pixel) => _choices >> pixel & 1;

        /// <summary>
        /// The choice of every pixel, each in as many bits as given, from the lowest.
        /// </summary>
        private long Choices(int bits) =>
            Enumerable.Range(0, _side * _side).Sum(pixel => (long)Choice(pixel) << (pixel * bits));
    }
}