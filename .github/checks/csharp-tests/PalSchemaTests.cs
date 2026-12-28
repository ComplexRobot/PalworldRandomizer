using System.Text.Json.Nodes;
using NUnit.Framework;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Randomizer.PalSpawn;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the PalSchema files, which version 2.16.6 writes, loads and refuses in the same way.
/// </summary>
public sealed class PalSchemaTests : GameAreaTests {
    /// <summary>The key of <see cref="MadeUpGameFileTests.FieldArea"/> in a PalSchema file.</summary>
    private const string _fieldClass = $"{FieldSpawner}_C";

    /// <summary>The key of <see cref="MadeUpGameFileTests.Egg"/> in a PalSchema file.</summary>
    private const string _eggClass = $"{EggSpawner}_C";

    /// <summary>The start of a file with one spawn group, up to the fields of its only spawn.</summary>
    private const string _spawnStart = $$"""{"{{_fieldClass}}": {"SpawnGroupList": [{"PalList": [{""";

    /// <summary>The end of a file that starts with <see cref="_spawnStart"/>.</summary>
    private const string _spawnEnd = "}]}]}}";

    /// <summary>The counts of a spawn and the weight of its group, up to the end of the file.</summary>
    private const string _countsAndEnd = """, "Num": 1, "Num_Max": 1}], "Weight": 1}]}}""";

    /// <summary>Every value of a spawn except its names, up to the end of the file.</summary>
    private const string _valuesAndEnd = """, "Level": 1, "Level_Max": 1""" + _countsAndEnd;

    /// <summary>The field of a spawn that names <see cref="MadeUpGameFileTests.Pal"/>.</summary>
    private const string _palField = $$""" "PalId": {"Key": "{{Pal}}"}""";

    /// <summary>The start of a file with one egg, up to the fields after its pal.</summary>
    private const string _eggStart = $$$"""
        {"{{{_eggClass}}}": {"SpawnPalEggLotteryDataArray": [{"PalEggData": {"PalMonsterId": {"Key": "{{{Pal}}}"}}
        """;

    /// <summary>The end of a file that starts with <see cref="_eggStart"/>.</summary>
    private const string _eggEnd = "}]}}";

    /// <summary>The start of a file with one row of the cages, up to the fields after its pal.</summary>
    private const string _cageStart = $$"""
        {"DT_CapturedCagePal": {"*": null, "1": {"FieldName": "{{Cage}}", "PalId": "{{Pal}}"
        """;

    /// <summary>The end of a file that starts with <see cref="_cageStart"/>.</summary>
    private const string _cageEnd = "}}}";

    /// <summary>
    /// The end of a CSV row, from the night flag on, for a spawn of <see cref="MadeUpGameFileTests.Pal"/> with the
    /// default levels and counts.
    /// </summary>
    private const string _defaultRowEnd = "False,Made-up Pal,False,1,1,1,1";

    /// <summary>
    /// The CSV row of <see cref="MadeUpGameFileTests.FieldArea"/> with one spawn that has every default.
    /// </summary>
    private const string _defaultFieldRow = $"green_A,0,1,{_defaultRowEnd}";

    /// <summary>
    /// The files hold the pal spawners, the eggs and the cages, and nothing about human bosses or damage.
    /// </summary>
    [Test]
    public void OnlySpawnersEggsAndCagesAreWritten() => Assert.That(Written().Select(file => file.FilePath),
        Is.EqualTo(["blueprints/PalSpawns.json", "blueprints/EggSpawns.json", "raw/Cages.json"]));

    /// <summary>
    /// A spawn group is written with its time of day, and each spawn with both name fields.
    /// </summary>
    [Test]
    public void EveryFieldOfASpawnGroupIsWritten() => Assert.That(WrittenGroup(0).ToJsonString(), Is.EqualTo(
        $$"""{"Weight":10,"OnlyTime":"Undefined","PalList":["""
        + $$"""{"PalId":{"Key":"{{Pal}}"},"NPCID":{"Key":"None"},"Level":5,"Level_Max":7,"Num":1,"Num_Max":2},"""
        + $$"""{"PalId":{"Key":"None"},"NPCID":{"Key":"{{Human}}"},"Level":5,"Level_Max":7,"Num":1,"Num_Max":1}]}"""));

    /// <summary>
    /// An empty spawn is written with the name RowName.
    /// </summary>
    [Test]
    public void AnEmptySpawnIsWrittenAsRowName() =>
        Assert.That((string?)WrittenGroup(2)["PalList"]![0]!["PalId"]!["Key"], Is.EqualTo("RowName"));

    /// <summary>
    /// The areas keep their order when a file changes one of them.
    /// </summary>
    [Test]
    public void LoadedAreasKeepTheirOrder() {
        List<AreaData> areas = Load(_eggStart + """, "Weight": 2.0""" + _eggEnd);
        Assert.That(Named(areas, Egg).Modified, Is.True);
        Assert.That(areas.Select(area => area.Filename),
            Is.EqualTo(Game.AreaData.Values.Select(area => area.Filename)));
    }

    /// <summary>
    /// A level, a count, a weight and a list that a file leaves out get their default, and fields that no spawner has
    /// are skipped.
    /// </summary>
    [TestCase(_spawnStart + _palField + _spawnEnd, FieldArea, _defaultFieldRow)]
    [TestCase(_spawnStart + _palField + """, "Other": 5000000000""" + _spawnEnd, FieldArea, _defaultFieldRow)]
    [TestCase($$$"""{"{{{_fieldClass}}}": {}}""", FieldArea, "green_A,,,,,,,,,")]
    [TestCase($$$"""{"{{{_fieldClass}}}": {"SpawnGroupList": [{"Weight": 5}]}}""", FieldArea, "")]
    [TestCase(_eggStart + _eggEnd, Egg, $"palegg_madeup,0,40,{_defaultRowEnd}")]
    [TestCase($$$"""{"{{{_eggClass}}}": {}}""", Egg, "palegg_madeup,,,,,,,,,")]
    [TestCase(_cageStart + _cageEnd, Cage, $"Cage:{Cage},0,10,{_defaultRowEnd}")]
    public void MissingValuesGetTheirDefault(string json, string filename, string rows) =>
        Assert.That(LoadedRows(json, filename), Is.EqualTo(rows));

    /// <summary>
    /// A whole number is a weight of an egg and of a cage, and a text or a fraction is a level.
    /// </summary>
    [TestCase(_eggStart + """, "Weight": 2""" + _eggEnd, Egg, $"palegg_madeup,0,80,{_defaultRowEnd}")]
    [TestCase(_cageStart + """, "Weight": 2""" + _cageEnd, Cage, $"Cage:{Cage},0,20,{_defaultRowEnd}")]
    [TestCase(_spawnStart + _palField + """, "Level": "2", "Level_Max": 2.6""" + _countsAndEnd, FieldArea,
        "green_A,0,1,False,Made-up Pal,False,2,3,1,1")]
    public void NumbersAreConverted(string json, string filename, string rows) =>
        Assert.That(LoadedRows(json, filename), Is.EqualTo(rows));

    /// <summary>
    /// A name field without a name counts as one that is not there.
    /// </summary>
    [TestCase($$""" "PalId": {}, "NPCID": {"Key": "{{Human}}"}""", Human)]
    [TestCase(""" "PalId": {}, "NPCID": {}""", "RowName")]
    public void ANameFieldCanLackItsName(string fields, string character) =>
        Assert.That(Characters(Named(Load(_spawnStart + fields + _valuesAndEnd), FieldArea)), Is.EqualTo([character]));

    /// <summary>
    /// A file that names an unknown character is refused.
    /// </summary>
    [TestCase(_spawnStart + _palField + _valuesAndEnd)]
    [TestCase(_eggStart + """, "Weight": 1.0""" + _eggEnd)]
    [TestCase(_cageStart + """, "Weight": 1.0, "MinLevel": 1, "MaxLevel": 1""" + _cageEnd)]
    public void AnUnknownCharacterIsRefused(string json) =>
        Assert.That(() => Load(json.Replace(Pal, "MadeUpStranger")), Throws.TypeOf<KeyNotFoundException>());

    /// <summary>
    /// The error text for a value of a wrong type is that of version 2.16.6, which names a class of its source code.
    /// </summary>
    [TestCase($$$"""{"{{{_fieldClass}}}": {"SpawnGroupList": [{"Weight": 1, "PalList": 2}]}}""",
        "PalSpawnerOneTribeInfo[]", "SpawnGroupList[0].PalList")]
    [TestCase(_spawnStart + """ "PalId": 2""" + _valuesAndEnd, "PalMonsterData", "SpawnGroupList[0].PalList[0].PalId")]
    [TestCase($$$"""{"{{{_eggClass}}}": {"SpawnPalEggLotteryDataArray": 2}}""",
        "PalMapObject+PickupItem+PalEggLotteryData[]", "SpawnPalEggLotteryDataArray")]
    [TestCase($$$"""{"{{{_eggClass}}}": {"SpawnPalEggLotteryDataArray": [{"PalEggData": 2, "Weight": 1.0}]}}""",
        "PalMapObject+PickupItem+PalEggData", "SpawnPalEggLotteryDataArray[0].PalEggData")]
    public void AWrongTypeIsNamedAsInTheReleasedVersion(string json, string className, string path) =>
        Assert.That(() => Load(json), Throws.Exception.Message.EqualTo(
            $"Error converting value 2 to type 'PalworldRandomizer.FileModify+{className}'. Path '{path}'."));

    /// <summary>
    /// A key that has the name of a cage in place of a spawner is skipped.
    /// </summary>
    [Test]
    public void AKeyOfAnotherKindIsSkipped() =>
        Assert.That(Load($$$"""{"{{{Cage}}}_C": {}}""").Select(area => area.Modified), Has.None.True);

    /// <summary>
    /// The PalSchema files of the unchanged areas.
    /// </summary>
    private List<FileModify.PalSchemaJson> Written() =>
        FileModify.GeneratePalSchema(Game, Game.AreaDataCopy(), new SettingsMetadata().Defaults());

    /// <summary>
    /// The spawn group of <see cref="MadeUpGameFileTests.FieldArea"/> at <paramref name="index"/> as the file of the
    /// pal spawners holds it.
    /// </summary>
    private JsonNode WrittenGroup(int index) =>
        JsonNode.Parse(Written()[0].JsonData)![_fieldClass]!["SpawnGroupList"]![index]!;

    /// <summary>
    /// The areas after a load of a PalSchema file with the text <paramref name="json"/>.
    /// </summary>
    private List<AreaData> Load(string json) {
        string path = Files.PathOf("Schema.json");
        File.WriteAllText(path, json);
        return FileModify.LoadPalSchema(Game, path);
    }

    /// <summary>
    /// The rows of a CSV file for the area <paramref name="filename"/> after a load of <paramref name="json"/>.
    /// </summary>
    private string LoadedRows(string json, string filename) {
        string[] lines = FileModify.GenerateCsv(Game, [Named(Load(json), filename)]).Split(Environment.NewLine);
        return string.Join('\n', lines[1..^1]);
    }
}