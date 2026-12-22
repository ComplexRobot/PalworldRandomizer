using NUnit.Framework;
using PalworldRandomizer.Presentation.Storage;

namespace ServicesTests;

/// <summary>
/// Tests of the entries that the page of the app adds to the error log.
/// </summary>
public sealed class ErrorLogTests {
    /// <summary>
    /// An error of the page becomes one entry, which starts with the time in UTC and holds the whole text of the error.
    /// </summary>
    [Test]
    public void AnErrorOfThePageBecomesOneEntry() {
        List<string> entries = [];
        IErrorLog log = new RecordedErrorLog(entries);
        log.AppendPageError("TypeError: no tab\n    at Tab.tsx:1");
        Assert.That(entries.Single(),
            Does.Match(@"^\d{4}-\d\d-\d\d \d\d:\d\d:\d\dZ\n.*TypeError: no tab\n    at Tab\.tsx:1\n"));
    }

    /// <summary>
    /// An error log that keeps each entry in <paramref name="entries"/>.
    /// </summary>
    /// <param name="entries">The list that takes each entry.</param>
    private sealed class RecordedErrorLog(List<string> entries) : IErrorLog {
        /// <inheritdoc/>
        public void Append(string entry) => entries.Add(entry);
    }
}