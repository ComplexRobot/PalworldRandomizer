namespace PalworldRandomizer.Core.Serializer;

/// <summary>
/// Thrown by <see cref="FileModify.ConvertCsv"/> when a row names a character that the game data does not know.
/// </summary>
/// <param name="name">The character name of the row.</param>
public sealed class UnknownCharacterNameException(string name) : Exception($"Unknown Character Name: \"{name}\"");