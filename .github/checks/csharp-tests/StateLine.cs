using System.Text.Json;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// The JSON texts of the states that the page reads, for the made-up game files.
/// </summary>
internal static class StateLine {
    /// <summary><see cref="MadeUpGameFiles.GameVersion"/> as JSON text.</summary>
    private const string _gameVersion = $"\"{MadeUpGameFiles.GameVersion}\"";

    /// <summary>
    /// The state Testing.
    /// </summary>
    public static string Testing(int request) => $$"""{"Kind":"Testing","Request":{{request}}}""";

    /// <summary>
    /// The state Loading of an archive with <see cref="MadeUpGameFiles.GameVersion"/>.
    /// </summary>
    public static string Loading(int request) =>
        $$"""{"Kind":"Loading","Request":{{request}},"GameVersion":{{_gameVersion}}}""";

    /// <summary>
    /// The state Ready of an archive with <see cref="MadeUpGameFiles.GameVersion"/>, up to the lists of the game.
    /// </summary>
    public static string ReadyStart(int request) =>
        $$"""{"Kind":"Ready","Request":{{request}},"GameVersion":{{_gameVersion}},"Lists":""";

    /// <summary>
    /// The state LoadingFailed of an archive with <see cref="MadeUpGameFiles.GameVersion"/>, up to the error.
    /// </summary>
    public static string LoadingFailedStart(int request) =>
        $$"""{"Kind":"LoadingFailed","Request":{{request}},"GameVersion":{{_gameVersion}},"Error":""";

    /// <summary>
    /// The state Refused with the state of each file and the game version, or null for none, up to the error.
    /// </summary>
    public static string RefusedStart(int request, GameFileState archive, GameFileState mappings, string? version) {
        string quoted = JsonSerializer.Serialize(version);
        return $$"""{"Kind":"Refused","Request":{{request}}"""
            + $$""","Archive":"{{Name(archive)}}","Mappings":"{{Name(mappings)}}","GameVersion":{{quoted}},"Error":""";
    }

    /// <summary>
    /// The name by which the page knows the state of a file. It is written out, so that a test fails when the enum
    /// gets another name.
    /// </summary>
    private static string Name(GameFileState state) => state switch {
        GameFileState.Passed => "Passed",
        GameFileState.Unopened => "Unopened",
        GameFileState.Unreadable => "Unreadable",
        GameFileState.OutOfDate => "OutOfDate",
        GameFileState.NotTested => "NotTested",
        _ => throw new ArgumentOutOfRangeException(nameof(state)),
    };
}