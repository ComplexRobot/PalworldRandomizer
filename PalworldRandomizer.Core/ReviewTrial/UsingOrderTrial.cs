using Microsoft.Win32.SafeHandles;
using System.Buffers;

using System.Collections.Concurrent;

namespace PalworldRandomizer.Core.ReviewTrial;

/// <summary>
/// Using directives with System after another namespace and an empty line between them.
/// </summary>
public static class UsingOrderTrial {
    /// <summary>
    /// The names of three types.
    /// </summary>
    public static string Names => nameof(SafeFileHandle) + nameof(ArrayPool<>) + nameof(ConcurrentBag<>);
}