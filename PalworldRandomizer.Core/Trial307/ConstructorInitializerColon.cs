namespace PalworldRandomizer.Core.Trial307;

/// <summary>
/// Plants IDE2004 (.editorconfig L184): a line break after the colon of a constructor initializer.
/// </summary>
public sealed class ConstructorInitializerColon {
    /// <summary>
    /// Builds it with an empty name.
    /// </summary>
    public ConstructorInitializerColon() :
        this(string.Empty) { }

    /// <summary>
    /// Builds it and writes the name to the console.
    /// </summary>
    /// <param name="name">The name to write.</param>
    public ConstructorInitializerColon(string name) => Console.WriteLine(name);
}