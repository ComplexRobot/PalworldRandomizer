using System.IO;
using CUE4Parse.UE4.Assets;
using CUE4Parse.UE4.Assets.Objects;
using CUE4Parse.UE4.Assets.Objects.Properties;
using CUE4Parse.UE4.Assets.Readers;
using CUE4Parse.UE4.Objects.Core.i18N;
using CUE4Parse.UE4.Objects.Core.Misc;
using CUE4Parse.UE4.Objects.UObject;
using CUE4Parse.UE4.Readers;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Reads a few rows of a large table with texts. CUE4Parse builds an object for each row, which takes most of the time
/// for a table with thousands of them, so this class steps over the rows that nobody asks for.
/// </summary>
internal static class TextRowReader {
    /// <summary>
    /// The file extension of the part of a package with the content. A package without it holds the content itself.
    /// </summary>
    private const string _contentExtension = ".uexp";

    /// <summary>The class of a table, whose properties stand before its rows.</summary>
    private const string _tableClass = "DataTable";

    /// <summary>The property of a table with the type of its rows.</summary>
    private const string _rowTypeProperty = "RowStruct";

    /// <summary>
    /// The two bytes before a row that has one column, with a value in it. A row with any other start goes to
    /// CUE4Parse.
    /// </summary>
    private const ushort _oneValue = 0x300;

    /// <summary>The number of texts in a text that has its place in the texts of a game.</summary>
    private const int _textParts = 3;

    /// <summary>
    /// Returns the text in the first column of each of <paramref name="rowNames"/> that the table at
    /// <paramref name="path"/> has, by the name of the row with case ignored. Throws one of the exceptions of
    /// <see cref="ContentCheck"/> when the table is missing or cannot be read to its end.
    /// </summary>
    public static Dictionary<string, string?> Read(VfsFileProvider files, string path, IEnumerable<string> rowNames) {
        VfsFileProvider.ReportDamagedContent();
        byte[] header = files.SaveAsset(path);
        string contentPath = Path.ChangeExtension(path, _contentExtension);
        bool isSplit = files.Files.ContainsKey(contentPath);
        using FByteArchive headerReader = new(path, header, files.Versions);
        using FByteArchive contentReader = new(path, isSplit ? files.SaveAsset(contentPath) : header, files.Versions);
        Package package = new(headerReader, isSplit ? contentReader : null, (FArchive?)null, null, files);
        using FAssetArchive table = new(contentReader, package, isSplit ? package.Summary.TotalHeaderSize : 0);
        table.SeekAbsolute(package.ExportMap[0].SerialOffset, SeekOrigin.Begin);
        string rowType = ReadRowType(table);
        HashSet<string> wanted = new(rowNames, StringComparer.OrdinalIgnoreCase);
        Dictionary<string, string?> texts = [with(StringComparer.OrdinalIgnoreCase)];

        for (int rowsLeft = table.Read<int>(); rowsLeft > 0; rowsLeft--) {
            string name = table.ReadFName().Text;

            if (wanted.Contains(name)) {
                texts[name] = ReadText(table, rowType);
            } else {
                StepOver(table, rowType);
            }
        }

        return texts;
    }

    /// <summary>
    /// Reads what stands before the number of the rows, and returns the name of the type of the rows.
    /// </summary>
    private static string ReadRowType(FAssetArchive table) {
        FStructFallback properties = new(table, _tableClass);

        // The ID that an object can have.
        if (table.ReadBoolean()) {
            table.Read<FGuid>();
        }

        return properties.GetOrDefault<FPackageIndex>(_rowTypeProperty).Name;
    }

    /// <summary>
    /// Reads a row and returns the text in its first column.
    /// </summary>
    private static string? ReadText(FAssetArchive table, string rowType) =>
        ((TextProperty)new FStructFallback(table, rowType).Properties[0].Tag!).Value?.Text;

    /// <summary>
    /// Steps over a row. CUE4Parse reads it when it is no single text with a place in the texts of a game.
    /// </summary>
    private static void StepOver(FAssetArchive table, string rowType) {
        long start = table.Position;

        if (table.Read<ushort>() == _oneValue) {
            table.Read<ETextFlag>();

            if (table.Read<ETextHistoryType>() == ETextHistoryType.Base) {
                for (int i = 0; i < _textParts; i++) {
                    table.SkipFString();
                }

                return;
            }
        }

        table.Position = start;
        _ = new FStructFallback(table, rowType);
    }
}