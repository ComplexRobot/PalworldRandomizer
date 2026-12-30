/**
 * The modules that a host, a worker, the browser or a tool loads, as paths or patterns relative to the renderer folder,
 * except Lint/KnipConfig.ts, which knip counts as an entry point itself.
 */
export const EntryPoints: readonly string[] = [
    "**/*.test.{ts,tsx}",
    "Browser/Host.ts",
    "Browser/ServiceWorker/IsolationWorker.ts",
    "Browser/WatchFiles.ts",
    "Bundling/Bundle.ts",
    "Bundling/MakePage.ts",
    "eslint.config.ts",
    "Notices/MakeNotices.ts",
    "PageReports/BrowserIcons.tsx",
    "PageReports/DesktopIcons.tsx",
    "PageReports/ReportPage.ts",
    "Tauri/ArchiveWorker.ts",
    "Tauri/Host.ts",
    "TestRunner/ReadableAssertions.ts",
    "TestRunner/ResultForms.ts",
    "TestRunner/RunTestFiles.ts",
    "TestRunner/RunTests.ts",
    "TestRunner/StartTests.ts",
    "TestRunner/TestReporter.ts",
    "UI/StartUI.tsx",
];