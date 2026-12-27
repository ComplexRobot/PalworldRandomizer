using System.Globalization;
using System.Text.Json;
using NUnit.Framework;
using PalworldRandomizer.Core.Serializer;

namespace CSharpTests;

/// <summary>
/// Tests of the date in the name of a generated file, on the table of formats and their results in
/// <c>.github/checks/FileNameDates.json</c>.
/// </summary>
public sealed class FileNameDateTests {
    /// <summary>
    /// Each format of the table gives its result.
    /// </summary>
    [TestCaseSource(nameof(Examples))]
    public void EachFormatGivesItsResult(FileNameExample example) => AssertResult(example);

    /// <summary>
    /// Each format gives the same result on a system with Thai settings, whose calendar counts other years.
    /// </summary>
    [TestCaseSource(nameof(Examples))]
    [SetCulture("th-TH")]
    public void EachFormatGivesItsResultInThai(FileNameExample example) => AssertResultInOtherCalendar(example);

    /// <summary>
    /// Each format gives the same result on a system with Persian settings, whose calendar counts other years, months
    /// and days.
    /// </summary>
    [TestCaseSource(nameof(Examples))]
    [SetCulture("fa-IR")]
    public void EachFormatGivesItsResultInPersian(FileNameExample example) => AssertResultInOtherCalendar(example);

    /// <summary>
    /// The entries of the table.
    /// </summary>
    private static IReadOnlyList<FileNameExample> Examples() {
        using Stream table = EmbeddedFile.Open("FileNameDates.json");
        return JsonSerializer.Deserialize<IReadOnlyList<FileNameExample>>(table)!;
    }

    /// <summary>
    /// Asserts that the calendar of the present settings counts another year, and then the result.
    /// </summary>
    private static void AssertResultInOtherCalendar(FileNameExample example) {
        Assert.That(CultureInfo.CurrentCulture.Calendar.GetYear(example.Time), Is.Not.EqualTo(example.Time.Year));
        AssertResult(example);
    }

    /// <summary>
    /// Asserts that the format of <paramref name="example"/> gives its result.
    /// </summary>
    private static void AssertResult(FileNameExample example) =>
        Assert.That(FileNameDate.Write(example.Time, example.Format), Is.EqualTo(example.Name));
}