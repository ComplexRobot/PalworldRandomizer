using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the files that a generation and a backup save, in a temporary folder. Each generation and each backup has a
/// number, which is the name of its only area and the random seed of the generation, so that a file tells whose it is.
/// </summary>
public sealed class GeneratedFileTests {
    /// <summary>The folder of the generations.</summary>
    private const string _generations = "Log";

    /// <summary>The folder of the backups.</summary>
    private const string _backups = "Backups";

    /// <summary>A format without a part of the date, which gives every file the same name.</summary>
    private const string _sameName = "File";

    /// <summary>The text of a file that the test puts there first.</summary>
    private const string _olderText = "older";

    /// <summary>The number of copies of the app that save at the same time.</summary>
    private const int _copyCount = 8;

    /// <summary>The number of times that each copy saves.</summary>
    private const int _savesPerCopy = 25;

    /// <summary>The folder of the running test, which stands for the data folder of the app.</summary>
    private string _folder = "";

    /// <summary>
    /// Creates the folder of the test.
    /// </summary>
    [SetUp]
    public void CreateFolder() => _folder = Directory.CreateTempSubdirectory().FullName;

    /// <summary>
    /// Deletes the folder of the test.
    /// </summary>
    [TearDown]
    public void DeleteFolder() => Directory.Delete(_folder, true);

    /// <summary>
    /// The files of a generation and of a backup have the current time in the format as their name.
    /// </summary>
    [Test]
    public void TheNamesFollowTheFormat() {
        const string format = "yyyy-MM-dd HH_mm";
        string before = FileNameDate.Write(DateTime.Now, format);
        Generate(1, format);
        BackUp(1, format);
        string[] dates = [before, FileNameDate.Write(DateTime.Now, format)];
        Assert.That(dates.Select(date => $"{date}.csv, {date}.json"),
            Has.Member(string.Join(", ", FileNames(_generations))));
        Assert.That(dates.Select(date => $"{date}.csv"), Has.Member(string.Join(", ", FileNames(_backups))));
    }

    /// <summary>
    /// A generation whose name an older CSV or JSON file has leaves that file as it is, and both of its own files get
    /// the same number.
    /// </summary>
    [TestCase("File.csv")]
    [TestCase("File.json")]
    public void AGenerationKeepsAnOlderFile(string name) {
        string older = WriteOlderFile(_generations, name);
        Generate(1, _sameName);
        Assert.That(File.ReadAllText(older), Is.EqualTo(_olderText));
        Assert.That(FileNames(_generations), Is.EqualTo(["File (2).csv", "File (2).json", name]));
    }

    /// <summary>
    /// A backup whose name an older file has leaves that file as it is.
    /// </summary>
    [Test]
    public void ABackupKeepsAnOlderFile() {
        string older = WriteOlderFile(_backups, "File.csv");
        BackUp(1, _sameName);
        Assert.That(File.ReadAllText(older), Is.EqualTo(_olderText));
        Assert.That(FileNames(_backups), Is.EqualTo(["File (2).csv", "File.csv"]));
    }

    /// <summary>
    /// When several copies of the app generate at the same time, no file of any generation is lost, and both files of
    /// each generation share their name.
    /// </summary>
    [Test]
    public async Task GenerationsAtTheSameTimeKeepAllFiles() {
        await SaveAtOnce(number => Generate(number, _sameName));
        string[] paths = CsvPaths(_generations);
        Assert.That(paths.Select(AreaNumber).Order(), Is.EqualTo(Enumerable.Range(0, _copyCount * _savesPerCopy)));
        Assert.That(paths.Select(path => Seed(Path.ChangeExtension(path, ".json"))),
            Is.EqualTo(paths.Select(AreaNumber)));
    }

    /// <summary>
    /// When several copies of the app save a backup at the same time, no backup is lost.
    /// </summary>
    [Test]
    public async Task BackupsAtTheSameTimeKeepAllFiles() {
        await SaveAtOnce(number => BackUp(number, _sameName));
        Assert.That(CsvPaths(_backups).Select(AreaNumber).Order(),
            Is.EqualTo(Enumerable.Range(0, _copyCount * _savesPerCopy)));
    }

    /// <summary>
    /// The newest file is restored, whether a backup or a generation wrote it.
    /// </summary>
    [TestCase(_generations, 1)]
    [TestCase(_backups, 2)]
    public void TheNewestFileIsRestored(string newest, int number) {
        Generate(1, _sameName);
        BackUp(2, _sameName);
        File.SetLastWriteTime(Path.Combine(_folder, newest, "File.csv"), DateTime.Now.AddDays(1));
        Assert.That(Randomize.RestoreBackup(GameData(number), [], Store()).Select(area => area.Filename),
            Is.EqualTo([$"{number}"]));
    }

    /// <summary>
    /// Runs the generation <paramref name="number"/>, which randomizes nothing, and saves its files.
    /// </summary>
    private void Generate(int number, string dateFormat) {
        SettingValues settings = new SettingsMetadata().Defaults();
        string[] options = [.. settings.Values.Where(setting => setting.Value is bool).Select(setting => setting.Key)];

        foreach (string option in options) {
            settings.Set(option, option == SettingNames.MethodNone);
        }

        settings.Set(SettingNames.RandomSeed, number);
        _ = Randomize.GeneratePalSpawns(GameData(number), settings, false, Store(), dateFormat);
    }

    /// <summary>
    /// Saves the backup <paramref name="number"/>.
    /// </summary>
    private void BackUp(int number, string dateFormat) {
        Data data = GameData(number);
        Randomize.SaveBackup(data, data.AreaDataCopy(), Store(), dateFormat);
    }

    /// <summary>
    /// Game data that holds nothing but an empty cage with the name <paramref name="number"/>. Only a load of game
    /// files can make game data otherwise, so this method calls the private constructor.
    /// </summary>
    private static Data GameData(int number) {
        var data = (Data)Activator.CreateInstance(typeof(Data), true)!;
        AreaData cage = new([], $"{number}") { AreaType = AreaType.Cage };
        data.AreaData.Add(cage.SimpleName, cage);
        return data;
    }

    /// <summary>
    /// A new store in the folder of the test, as each copy of the app has one.
    /// </summary>
    private GeneratedFileStore Store() => new(_folder);

    /// <summary>
    /// Calls <paramref name="save"/> with each number from 0 on, on one thread for each copy of the app, which all
    /// start together.
    /// </summary>
    private static async Task SaveAtOnce(Action<int> save) {
        using Barrier start = new(_copyCount);
        await Task.WhenAll(Enumerable.Range(0, _copyCount)
            .Select(copy => Task.Factory.StartNew(() => {
                start.SignalAndWait();

                foreach (int number in Enumerable.Range(copy * _savesPerCopy, _savesPerCopy)) {
                    save(number);
                }
            }, CancellationToken.None, TaskCreationOptions.LongRunning, TaskScheduler.Default)));
    }

    /// <summary>
    /// Writes a file with <see cref="_olderText"/> and returns its path.
    /// </summary>
    private string WriteOlderFile(string folder, string name) {
        string path = Path.Combine(Directory.CreateDirectory(Path.Combine(_folder, folder)).FullName, name);
        File.WriteAllText(path, _olderText);
        return path;
    }

    /// <summary>
    /// The names of all files in the folder <paramref name="folder"/>, in the order of their characters.
    /// </summary>
    private IEnumerable<string> FileNames(string folder) => new DirectoryInfo(Path.Combine(_folder, folder)).GetFiles()
        .Select(file => file.Name)
        .Order(StringComparer.Ordinal);

    /// <summary>
    /// The paths of the CSV files in the folder <paramref name="folder"/>.
    /// </summary>
    private string[] CsvPaths(string folder) => Directory.GetFiles(Path.Combine(_folder, folder), "*.csv");

    /// <summary>
    /// The number in the CSV file at <paramref name="path"/>, whose second line names the cage.
    /// </summary>
    private static int AreaNumber(string path) =>
        int.Parse(File.ReadLines(path).ElementAt(1).Split(',')[0]["Cage:".Length..]);

    /// <summary>
    /// The random seed in the JSON file at <paramref name="path"/>.
    /// </summary>
    private static int Seed(string path) {
        using var options = JsonDocument.Parse(File.ReadAllText(path));
        return options.RootElement.GetProperty(SettingNames.RandomSeed).GetInt32();
    }
}