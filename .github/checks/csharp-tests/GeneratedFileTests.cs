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
[FixtureLifeCycle(LifeCycle.InstancePerTestCase)]
public sealed class GeneratedFileTests : TemporaryFolder {
    /// <summary>The folder of the generations.</summary>
    private const string _generations = "Log";

    /// <summary>The folder of the backups.</summary>
    private const string _backups = "Backups";

    /// <summary>A format without a part of the date, which gives every file the same name.</summary>
    private const string _sameName = "File";

    /// <summary>The name of the first CSV file with that format.</summary>
    private const string _sameCsvName = $"{_sameName}.csv";

    /// <summary>The name of the first JSON file with that format.</summary>
    private const string _sameJsonName = $"{_sameName}.json";

    /// <summary>The text of a file that the test puts there first.</summary>
    private const string _olderText = "older";

    /// <summary>The number of copies of the app that save at the same time.</summary>
    private const int _copyCount = 8;

    /// <summary>The number of times that each copy saves.</summary>
    private const int _savesPerCopy = 25;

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
    /// The JSON file of a generation holds each rarity weight as at least 1, as the generation used it. The settings
    /// themselves keep their weights of 0.
    /// </summary>
    [Test]
    public void TheOptionsHoldTheRaisedWeights() {
        SettingValues settings = new SettingsMetadata().Defaults();
        int[] weights = [.. settings.IntList(SettingNames.WeightCustom)];
        Data data = GameData(1);
        AreaFiles.SaveGeneration(data, settings, data.AreaDataCopy(), Store(), _sameName);
        JsonElement saved = SavedSetting(PathOf(Path.Combine(_generations, _sameJsonName)), SettingNames.WeightCustom);
        Assert.That(saved.EnumerateArray().Select(weight => weight.GetInt32()),
            Is.EqualTo(weights.Select(weight => Math.Max(1, weight))));
        Assert.That(settings.IntList(SettingNames.WeightCustom), Is.EqualTo(weights).And.Member(0));
    }

    /// <summary>
    /// A generation whose name an older CSV or JSON file has leaves that file as it is, and both of its own files get
    /// the same number.
    /// </summary>
    [TestCase(_sameCsvName)]
    [TestCase(_sameJsonName)]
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
        string older = WriteOlderFile(_backups, _sameCsvName);
        BackUp(1, _sameName);
        Assert.That(File.ReadAllText(older), Is.EqualTo(_olderText));
        Assert.That(FileNames(_backups), Is.EqualTo(["File (2).csv", _sameCsvName]));
    }

    /// <summary>
    /// An older file whose name differs from that of a generation only in the case of its letters stays as it is. The
    /// name is free on Linux and taken on Windows and macOS, whose file systems ignore the case.
    /// </summary>
    [TestCase("file.csv")]
    [TestCase("file.json")]
    public void AGenerationKeepsAnOlderFileInAnotherCase(string name) {
        string older = WriteOlderFile(_generations, name);
        Generate(1, _sameName);
        string saved = OperatingSystem.IsLinux() ? _sameName : $"{_sameName} (2)";
        Assert.That(File.ReadAllText(older), Is.EqualTo(_olderText));
        Assert.That(FileNames(_generations), Is.EqualTo([$"{saved}.csv", $"{saved}.json", name]));
    }

    /// <summary>
    /// When several copies of the app generate at the same time, no file of any generation is lost, and both files of
    /// each generation share their name.
    /// </summary>
    [Test]
    public async Task GenerationsAtTheSameTimeKeepAllFiles() {
        await SaveAtOnce(number => Generate(number, _sameName));
        string[] paths = CsvPaths(_generations);
        AssertNoneLost(paths);
        Assert.That(paths.Select(path => Seed(Path.ChangeExtension(path, ".json"))),
            Is.EqualTo(paths.Select(AreaNumber)));
    }

    /// <summary>
    /// When several copies of the app save a backup at the same time, no backup is lost.
    /// </summary>
    [Test]
    public async Task BackupsAtTheSameTimeKeepAllFiles() {
        await SaveAtOnce(number => BackUp(number, _sameName));
        AssertNoneLost(CsvPaths(_backups));
    }

    /// <summary>
    /// The newest file is restored, whether a backup or a generation wrote it.
    /// </summary>
    [TestCase(_generations, 1)]
    [TestCase(_backups, 2)]
    public void TheNewestFileIsRestored(string newest, int number) {
        Generate(1, _sameName);
        BackUp(2, _sameName);
        File.SetLastWriteTime(PathOf(Path.Combine(newest, _sameCsvName)), DateTime.Now.AddDays(1));
        Assert.That(AreaFiles.RestoreNewest(GameData(number), [], Store()).Select(area => area.Filename),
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
        Data data = GameData(number);
        List<AreaData> areas =
            Randomize.GeneratePalSpawns(data, settings, new Dictionary<string, string[]>(), false);
        AreaFiles.SaveGeneration(data, settings, areas, Store(), dateFormat);
    }

    /// <summary>
    /// Saves the backup <paramref name="number"/>.
    /// </summary>
    private void BackUp(int number, string dateFormat) {
        Data data = GameData(number);
        AreaFiles.SaveBackup(data, data.AreaDataCopy(), Store(), dateFormat);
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
    private GeneratedFileStore Store() => new(PathOf(""));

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
    /// Asserts that the CSV files at <paramref name="paths"/> hold each number that <see cref="SaveAtOnce"/> gives
    /// once.
    /// </summary>
    private static void AssertNoneLost(IEnumerable<string> paths) => Assert.That(paths.Select(AreaNumber).Order(),
        Is.EqualTo(Enumerable.Range(0, _copyCount * _savesPerCopy)));

    /// <summary>
    /// Writes a file with <see cref="_olderText"/> and returns its path.
    /// </summary>
    private string WriteOlderFile(string folder, string name) {
        string path = Path.Combine(Directory.CreateDirectory(PathOf(folder)).FullName, name);
        File.WriteAllText(path, _olderText);
        return path;
    }

    /// <summary>
    /// The names of all files in the folder <paramref name="folder"/>, in the order of their characters.
    /// </summary>
    private IEnumerable<string> FileNames(string folder) => new DirectoryInfo(PathOf(folder)).GetFiles()
        .Select(file => file.Name)
        .Order(StringComparer.Ordinal);

    /// <summary>
    /// The paths of the CSV files in the folder <paramref name="folder"/>.
    /// </summary>
    private string[] CsvPaths(string folder) => Directory.GetFiles(PathOf(folder), "*.csv");

    /// <summary>
    /// The number in the CSV file at <paramref name="path"/>, whose second line names the cage.
    /// </summary>
    private static int AreaNumber(string path) =>
        int.Parse(File.ReadLines(path).ElementAt(1).Split(',')[0]["Cage:".Length..]);

    /// <summary>
    /// The random seed in the JSON file at <paramref name="path"/>.
    /// </summary>
    private static int Seed(string path) => SavedSetting(path, SettingNames.RandomSeed).GetInt32();

    /// <summary>
    /// The value of the setting <paramref name="name"/> in the JSON file at <paramref name="path"/>.
    /// </summary>
    private static JsonElement SavedSetting(string path, string name) {
        using var options = JsonDocument.Parse(File.ReadAllText(path));
        return options.RootElement.GetProperty(name).Clone();
    }
}