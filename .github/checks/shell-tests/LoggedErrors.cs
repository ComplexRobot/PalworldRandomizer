using System.Collections.Immutable;
using Avalonia;

namespace ShellTests;

/// <summary>
/// The errors the app logs during the headless tests, kept until a test takes them. A test that expects the app to
/// log an error takes it through <see cref="Of"/> and <see cref="Take"/>, and <see cref="FailOnLoggedErrorsAttribute"/>
/// fails each test after which an error is left.
/// </summary>
public sealed class LoggedErrors {
    /// <summary>
    /// The key of the app's resource that holds its logged errors.
    /// </summary>
    private const string _resourceKey = "ShellTests.LoggedErrors";

    /// <summary>
    /// The errors logged and not taken yet, oldest first.
    /// </summary>
    private ImmutableList<Exception> _errors = [];

    /// <summary>
    /// The logged errors kept in the resources of <paramref name="app"/>.
    /// </summary>
    /// <param name="app">The app the headless tests run in.</param>
    /// <returns>The logged errors that <see cref="KeepIn"/> put there.</returns>
    public static LoggedErrors Of(Application app) => (LoggedErrors)app.Resources[_resourceKey]!;

    /// <summary>
    /// Puts these logged errors into the resources of <paramref name="app"/>, where <see cref="Of"/> finds them.
    /// </summary>
    /// <param name="app">The app whose errors these are.</param>
    public void KeepIn(Application app) => app.Resources[_resourceKey] = this;

    /// <summary>
    /// Adds <paramref name="exception"/> to the errors not taken yet. Any thread may call it.
    /// </summary>
    /// <param name="exception">The error the app logged.</param>
    public void Add(Exception exception) => ImmutableInterlocked.Update(ref _errors, list => list.Add(exception));

    /// <summary>
    /// Removes and returns every error not taken yet. Any thread may call it.
    /// </summary>
    /// <returns>The errors logged since the last call, oldest first.</returns>
    public IReadOnlyList<Exception> Take() => Interlocked.Exchange(ref _errors, []);
}