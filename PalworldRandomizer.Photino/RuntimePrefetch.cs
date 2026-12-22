using System.Collections.Concurrent;
using System.Globalization;

namespace PalworldRandomizer.Photino;

/// <summary>
/// Diagnostic only: reads the files that WebView2 loads from the disk ahead of it, several parts at once.
/// </summary>
internal static class RuntimePrefetch {
    /// <summary>
    /// The bytes that one read takes.
    /// </summary>
    private const int _part = 1 << 22;

    /// <summary>
    /// The files of the runtime that every start reads.
    /// </summary>
    private static readonly string[] _files = [
        "EBWebView\\x64\\EmbeddedBrowserWebView.dll", "msedge_elf.dll", "msedgewebview2.exe", "msedge.dll", "icudtl.dat",
        "resources.pak", "v8_context_snapshot.bin", "msedge_100_percent.pak", "Locales\\en-US.pak", "libEGL.dll",
        "libGLESv2.dll", "msedge_renderer.dll",
    ];

    /// <summary>
    /// Starts the reads on the thread pool.
    /// </summary>
    public static void Start(StartTimeline timeline) {
        string root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
            "Microsoft", "EdgeWebView", "Application");
        string folder = Directory.GetDirectories(root).First(static path => char.IsDigit(Path.GetFileName(path)[0]));
        List<(string File, long Offset)> parts = [.. _files.Select(file => Path.Combine(folder, file)).Where(File.Exists)
            .SelectMany(static file => Enumerable.Range(0, (int)((new FileInfo(file).Length + _part - 1) / _part))
                .Select(index => (file, (long)index * _part)))];
        timeline.Mark(string.Create(CultureInfo.InvariantCulture, $"prefetch of {parts.Count} parts begins"));
        _ = Task.Run(() => {
            _ = Parallel.ForEach(Partitioner.Create(parts, EnumerablePartitionerOptions.NoBuffering), new ParallelOptions { MaxDegreeOfParallelism = 16 }, static part => {
                using var handle = File.OpenHandle(part.File);
                _ = RandomAccess.Read(handle, new byte[_part], part.Offset);
            });
            timeline.Mark("prefetch done");
        });
    }
}