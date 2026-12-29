using System.Buffers.Binary;
using System.IO;
using System.IO.Compression;
using System.IO.Hashing;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Turns pixels into the bytes of a PNG file. Calls no native library but the zlib that .NET itself brings for every
/// system and for the browser.
/// </summary>
internal static class PngFile {
    /// <summary>The extension in the name of a PNG file.</summary>
    public const string Extension = ".png";

    /// <summary>The number of bytes of a pixel, one each for red, green, blue and alpha.</summary>
    private const int _pixelLength = 4;

    /// <summary>The value in the header for 8 bits in each channel of a pixel.</summary>
    private const byte _channelDepth = 8;

    /// <summary>The value in the header for pixels of red, green, blue and alpha.</summary>
    private const byte _colorWithAlpha = 6;

    /// <summary>The bytes with which every PNG file starts.</summary>
    private static ReadOnlySpan<byte> Signature => [0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A];

    /// <summary>
    /// The PNG file of <paramref name="pixels"/>, which holds the rows from the top, each from the left, with 4 bytes
    /// for each pixel: red, green, blue and alpha. The three zeros of the header stand for the one compression and the
    /// one set of filters that PNG has, and for rows in their order.
    /// </summary>
    public static byte[] Encode(byte[] pixels, int width, int height) {
        byte[] header = [
            .. BigEndian((uint)width), .. BigEndian((uint)height), _channelDepth, _colorWithAlpha, 0, 0, 0,
        ];
        byte[] rows = Compress(FilterRows(pixels, width * _pixelLength, height));
        return [.. Signature, .. Chunk("IHDR"u8, header), .. Chunk("IDAT"u8, rows), .. Chunk("IEND"u8, [])];
    }

    /// <summary>
    /// A part of a PNG file: the length of its data, its type, its data and the checksum of the type and the data.
    /// </summary>
    private static byte[] Chunk(ReadOnlySpan<byte> type, ReadOnlySpan<byte> data) {
        byte[] content = [.. type, .. data];
        return [.. BigEndian((uint)data.Length), .. content, .. BigEndian(Crc32.HashToUInt32(content))];
    }

    /// <summary>
    /// The rows of the pixels, each behind the number of its filter. That is 0 for none, with which the icons of the
    /// game take less space than with any other.
    /// </summary>
    private static byte[] FilterRows(byte[] pixels, int rowLength, int height) {
        byte[] rows = new byte[pixels.Length + height];

        for (int row = 0; row < height; row++) {
            pixels.AsSpan(row * rowLength, rowLength).CopyTo(rows.AsSpan(row * (rowLength + 1) + 1));
        }

        return rows;
    }

    /// <summary>
    /// The bytes in the zlib format, at the level that takes the least time.
    /// </summary>
    private static byte[] Compress(byte[] bytes) {
        using MemoryStream compressed = new();

        using (ZLibStream compressor = new(compressed, CompressionLevel.Fastest)) {
            compressor.Write(bytes);
        }

        return compressed.ToArray();
    }

    /// <summary>
    /// The 4 bytes of the number, the highest first.
    /// </summary>
    private static byte[] BigEndian(uint number) {
        byte[] bytes = new byte[sizeof(uint)];
        BinaryPrimitives.WriteUInt32BigEndian(bytes, number);
        return bytes;
    }
}