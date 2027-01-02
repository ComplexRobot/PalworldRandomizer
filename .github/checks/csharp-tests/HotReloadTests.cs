using NUnit.Framework;
using PalworldRandomizer.Desktop;

namespace CSharpTests;

/// <summary>
/// The test of the code for Hot Reload. It runs alone, because each process that another test starts meanwhile would
/// get the variable too and end at once, since the code does not exist.
/// </summary>
[NonParallelizable]
public sealed class HotReloadTests {
    /// <summary>
    /// The host does not hand the code for Hot Reload to the copy.
    /// </summary>
    [Test]
    public void TheHostGetsNoCodeForHotReload() {
        Environment.SetEnvironmentVariable(StartupHook.Variable, "hook.dll");

        try {
            Assert.That(HostPipe.HostStart("name").Environment.Keys, Does.Not.Contain(StartupHook.Variable));
        } finally {
            Environment.SetEnvironmentVariable(StartupHook.Variable, null);
        }
    }
}