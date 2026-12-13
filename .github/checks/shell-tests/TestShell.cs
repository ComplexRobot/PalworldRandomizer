using Microsoft.Extensions.Time.Testing;
using PalworldRandomizer.Localization;
using PalworldRandomizer.ViewModels;

namespace ShellTests;

/// <summary>
/// A shell made for a test, and the fake clock it runs on.
/// </summary>
public sealed class TestShell(ShellViewModel shell, FakeTimeProvider clock) {
    /// <summary>
    /// The shell.
    /// </summary>
    public ShellViewModel Shell { get; } = shell;

    /// <summary>
    /// The clock the shell runs on, which a test moves on by hand.
    /// </summary>
    public FakeTimeProvider Clock { get; } = clock;

    /// <summary>
    /// A shell in the language of <paramref name="texts"/> that shows <paramref name="version"/> and the word for
    /// <paramref name="buildKind"/>, on a fake clock of its own.
    /// </summary>
    public static TestShell Create(ITexts texts, string version, BuildKind buildKind) {
        FakeTimeProvider clock = new();
        return new(new(texts, clock, version, buildKind), clock);
    }
}