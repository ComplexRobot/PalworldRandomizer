using NUnit.Framework;
using PalworldRandomizer.Core.PalworldDefinitions;
using PalworldRandomizer.Core.Randomizer;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the names of the characters in the languages of the app. NAMES of made_up_game_files.py holds the names in
/// the made-up game files.
/// </summary>
public sealed class CharacterNameTests : MadeUpGameFileTests {
    /// <summary>The English name of the pal.</summary>
    private const string _englishPal = "Made-up Pal";

    /// <summary>The English name of the human.</summary>
    private const string _englishHuman = "Made-up Human";

    /// <summary>The European Spanish name of the human.</summary>
    private const string _spanishHuman = "Humano inventado";

    /// <summary>A human of a tower boss whose name the app holds.</summary>
    private const string _towerHuman = "SnowBoss";

    /// <summary>The ID of the text that replaces the name of a pal in <see cref="NameWith"/>.</summary>
    private const string _otherTextId = "OtherText";

    /// <summary>
    /// One loading reads the names in every language of the app.
    /// </summary>
    [Test]
    public void OneLoadingReadsEveryLanguage() =>
        Assert.That(LoadArchive(MadeUpGameFiles.Archive).Names.Keys,
            Is.EqualTo(LanguageList.Read().Select(choice => choice.Code)));

    /// <summary>
    /// Each language has its own names once the archive is closed. Japanese comes from the tables outside the folders
    /// of the languages, es-ES from the folder es, es-419 from the folder es-MX, and a language that the game files
    /// lack has the English names. A placeholder of the game is no name.
    /// </summary>
    [TestCase("en", _englishPal, _englishHuman)]
    [TestCase("ja", "架空のパル", "架空の人間")]
    [TestCase("de", "Erfundenes Pal", null)]
    [TestCase("es-ES", "Pal inventado", _spanishHuman)]
    [TestCase("es-419", "Pal imaginario", "Humano imaginario")]
    [TestCase("nl", _englishPal, _englishHuman)]
    [TestCase("fr", _englishPal, _englishHuman)]
    public void EachLanguageHasItsNames(string language, string pal, string? human) {
        Data game = LoadArchive(MadeUpGameFiles.Archive);
        Assert.That((game.NameIn(language, Pal), game.NameIn(language, Human)), Is.EqualTo((pal, human)));
    }

    /// <summary>
    /// Game files load whose table of one language is damaged or empty. No name of that table counts, the English ones
    /// take their place, and the other table of the language keeps its names.
    /// </summary>
    [TestCase("archive_damaged_names.pak")]
    [TestCase("archive_empty_names.pak")]
    public void ADamagedTableGivesTheEnglishNames(string name) {
        Data game = LoadArchive(name);
        Assert.That((game.NameIn("es-ES", Pal), game.NameIn("es-ES", Human)),
            Is.EqualTo((_englishPal, _spanishHuman)));
    }

    /// <summary>
    /// What uses English names shows a pal without a name by its internal name, without the prefix of a boss, and a
    /// human without a name by a hyphen.
    /// </summary>
    [Test]
    public void EnglishTextsReplaceAMissingName() {
        Data game = LoadArchive(MadeUpGameFiles.AreasArchive);
        string[] characters = ["MadeUpNightPal", "BOSS_MadeUpNightPal", Human];
        Assert.That(characters.Select(character => game.NameIn(GameLanguages.English, character)), Is.All.Null);
        Assert.That(characters.Select(character => game.PalName[character]),
            Is.EqualTo(["MadeUpNightPal", "MadeUpNightPal", "-"]));
    }

    /// <summary>
    /// A tower human without a name in the game has the one that the app holds, in every language and for the output
    /// log. Another human without a name has none.
    /// </summary>
    [Test]
    public void TheAppNamesATowerHumanWithoutAName() {
        Data game = LoadArchive(MadeUpGameFiles.GroupsArchive);
        Assert.That(game.Names.Keys.Select(language => game.NameIn(language, _towerHuman)), Is.All.EqualTo("Victor"));
        Assert.That(game.PalName[_towerHuman], Is.EqualTo("Victor"));
        Assert.That(game.Names.Keys.Select(language => game.NameIn(language, "MadeUpTowerBoss")), Is.All.Null);
    }

    /// <summary>
    /// The name that the game has for a tower human goes before the one that the app holds, which still takes the place
    /// of a placeholder.
    /// </summary>
    [Test]
    public void TheGameNamesATowerHumanFirst() {
        Data game = LoadArchive(MadeUpGameFiles.GroupsArchive);
        game.PalData[_towerHuman].OverrideNameTextId = Human;
        Assert.That((game.NameIn(GameLanguages.English, _towerHuman), game.NameIn("de", _towerHuman)),
            Is.EqualTo((_englishHuman, "Victor")));
    }

    /// <summary>
    /// A placeholder of the game is no name in any language, and neither is a missing or an empty text.
    /// </summary>
    [TestCase(null)]
    [TestCase("")]
    [TestCase(" ")]
    [TestCase("-")]
    [TestCase("Unidentified Pal")]
    [TestCase("en_text")]
    [TestCase("de_Text")]
    [TestCase("ko_Text")]
    [TestCase("ru_Text")]
    [TestCase("pt-BR_Text")]
    [TestCase("zh_Hans_Text")]
    [TestCase("zh_Hant_Text")]
    public void APlaceholderIsNoName(string? text) => Assert.That(NameWith(Pal, text), Is.Null);

    /// <summary>
    /// A name is the text of the game without the spaces around it, and a variant gets no addition to it.
    /// </summary>
    [TestCase(Pal, "Made-up_Text")]
    [TestCase(Pal, " Un-named ")]
    [TestCase($"RAID_{Pal}", _englishPal)]
    [TestCase($"PREDATOR_{Pal}", _englishPal)]
    [TestCase($"{Pal}_Flower", _englishPal)]
    public void ANameIsThePlainText(string key, string text) =>
        Assert.That(NameWith(key, text), Is.EqualTo(text.Trim()));

    /// <summary>
    /// The text that a pal names replaces the one for its internal name, unless the game lacks it.
    /// </summary>
    [TestCase(_otherTextId, "Other")]
    [TestCase("MissingText", _englishPal)]
    public void ATextIdReplacesTheName(string textId, string expected) =>
        Assert.That(NameWith(Pal, _englishPal, textId), Is.EqualTo(expected));

    /// <summary>
    /// The name of a pal with the internal name <paramref name="key"/> from tables that hold <paramref name="text"/>
    /// for that name and one other text. The pal names the text with the ID <paramref name="textId"/>.
    /// </summary>
    private string? NameWith(string key, string? text, string? textId = null) {
        CharacterData character = LoadArchive(MadeUpGameFiles.Archive).PalData[Pal];
        character.OverrideNameTextId = textId;
        Dictionary<string, string?> pals = new() { [$"PAL_NAME_{key}"] = text, [_otherTextId] = "Other" };
        return new NameTexts(pals, new Dictionary<string, string?>()).NameOf(key, character);
    }
}