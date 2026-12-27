using System.IO;
using System.Text;

namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Keeps the generated files below <paramref name="folder"/>, those of the generations in the folder <c>Log</c> and the
/// backups in the folder <c>Backups</c>.
/// </summary>
/// <param name="folder">The folder that holds both folders.</param>
public sealed class GeneratedFileStore(string folder) : IGeneratedFileStore {
    /// <summary>The name of the folder that holds the files of the generations.</summary>
    private const string _generationFolder = "Log";

    /// <summary>The name of the folder that holds the backups.</summary>
    private const string _backupFolder = "Backups";

    /// <summary>The extension of a file with areas.</summary>
    private const string _csvExtension = ".csv";

    /// <summary>The extension of a file with options.</summary>
    private const string _jsonExtension = ".json";

    /// <inheritdoc/>
    public void SaveGeneration(string dateFormat, string csv, string json) =>
        File.WriteAllText(SaveCsv(_generationFolder, dateFormat, csv) + _jsonExtension, json);

    /// <inheritdoc/>
    public void SaveBackup(string dateFormat, string csv) => SaveCsv(_backupFolder, dateFormat, csv);

    /// <inheritdoc/>
    public string[]? ReadNewestCsv() {
        FileInfo? newest = ((IEnumerable<string>)[_backupFolder, _generationFolder])
            .Select(name => new DirectoryInfo(Path.Combine(folder, name)))
            .Where(directory => directory.Exists)
            .SelectMany(directory => directory.GetFiles($"*{_csvExtension}"))
            .MaxBy(file => file.LastWriteTime);
        return newest == null ? null : File.ReadAllLines(newest.FullName, Encoding.UTF8);
    }

    /// <summary>
    /// Saves <paramref name="csv"/> in the folder <paramref name="name"/> and returns the path of the file without its
    /// extension. No JSON file has the same path and name. Each copy of the app creates its CSV file first, so no other
    /// copy saves a JSON file there afterward.
    /// </summary>
    private string SaveCsv(string name, string dateFormat, string csv) {
        string directory = Directory.CreateDirectory(Path.Combine(folder, name)).FullName;
        string date = FileNameDate.Write(DateTime.Now, dateFormat);
        string path = Enumerable.Range(1, int.MaxValue)
            .Select(number => Path.Combine(directory, number == 1 ? date : $"{date} ({number})"))
            .First(free => !File.Exists(free + _jsonExtension) && TryCreate(free + _csvExtension));
        File.WriteAllText(path + _csvExtension, csv, Encoding.UTF8);
        return path;
    }

    /// <summary>
    /// Creates an empty file at <paramref name="path"/> and returns true, or returns false when a file is there. The
    /// system does both in one step, so that only one of several copies of the app gets the path.
    /// </summary>
    private static bool TryCreate(string path) {
        try {
            File.Open(path, FileMode.CreateNew).Dispose();
            return true;
        } catch (IOException) when (File.Exists(path)) {
            return false;
        }
    }
}