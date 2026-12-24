/**
 * The modules that a host, a worker, the browser or a tool loads, as paths or patterns relative to the renderer folder,
 * except Lint/KnipConfig.ts, which knip counts as an entry point itself.
 */
export const EntryPoints: readonly string[] = [
    "Browser/Host.ts",
    "Browser/ServiceWorker/IsolationWorker.ts",
    "Bundling/Bundle.ts",
    "eslint.config.ts",
    "Lint/Tests/CompilerCases.test.ts",
    "Lint/Tests/LayoutCases.test.ts",
    "Lint/Tests/ProjectCases.test.ts",
    "Lint/Tests/ReactCases.test.ts",
    "Lint/Tests/SettingsCases.test.ts",
    "Lint/Tests/StructureCases.test.ts",
    "Lint/Tests/SyntaxCases.test.ts",
    "Notices/MakeNotices.ts",
    "Notices/Notices.test.ts",
    "PageReports/PageReporter.test.ts",
    "PageReports/ReportPage.ts",
    "RendererTests/ErrorText.test.ts",
    "RendererTests/FailOnLoggedErrors.ts",
    "RendererTests/Splash.test.ts",
    "Tauri/**/*.test.ts",
    "Tauri/Host.ts",
    "UI/**/*.test.{ts,tsx}",
    "UI/StartUI.tsx",
];