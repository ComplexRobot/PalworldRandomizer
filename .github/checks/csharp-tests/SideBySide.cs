using NUnit.Framework;

[assembly: Parallelizable(ParallelScope.Fixtures)]
[assembly: LevelOfParallelism(CSharpTests.SideBySide.TestCount)]

namespace CSharpTests;

/// <summary>
/// The settings with which the tests run side by side.
/// </summary>
[SetUpFixture]
internal sealed class SideBySide {
    /// <summary>The most tests that run at once. They are more than the processors, because many wait.</summary>
    public const int TestCount = 16;

    /// <summary>The number of threads that .NET starts without a pause.</summary>
    private const int _threadCount = 64;

    /// <summary>
    /// Has .NET start a thread at once for each piece of work of the tests. It otherwise adds one after the other while
    /// most of them wait for work that has no thread yet.
    /// </summary>
    [OneTimeSetUp]
    public void ProvideThreads() => Assert.That(ThreadPool.SetMinThreads(_threadCount, _threadCount));
}