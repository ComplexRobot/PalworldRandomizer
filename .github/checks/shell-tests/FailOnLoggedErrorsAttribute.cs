using Avalonia;
using Avalonia.Threading;
using NUnit.Framework;
using NUnit.Framework.Interfaces;

[assembly: ShellTests.FailOnLoggedErrors]

namespace ShellTests;

/// <summary>
/// After each test whose own code passed, runs the jobs left in the dispatcher's queue and fails the test when the
/// app holds logged errors that no test took. The failure message holds each of those errors in full.
/// </summary>
[AttributeUsage(AttributeTargets.Assembly)]
public sealed class FailOnLoggedErrorsAttribute : TestActionAttribute {
    /// <summary>
    /// Runs <see cref="AfterTest"/> after each test of the assembly, not once after the whole assembly.
    /// </summary>
    public override ActionTargets Targets => ActionTargets.Test;

    /// <summary>
    /// Fails the test when the app logged errors since the previous test's check, and lists those errors. Does nothing
    /// before the first headless test has started the app, and nothing after a test that ran off the app's thread.
    /// </summary>
    /// <param name="test">The test that has just run.</param>
    public override void AfterTest(ITest test) {
        if (Application.Current is not { } app || !app.CheckAccess()) {
            return;
        }

        Dispatcher.UIThread.RunJobs();
        IReadOnlyList<Exception> errors = LoggedErrors.Of(app).Take();

        if (errors.Count > 0) {
            Assert.Fail("Errors the app logged since the previous test's check, which the test did not take:"
                + Environment.NewLine + string.Join(Environment.NewLine, errors));
        }
    }
}