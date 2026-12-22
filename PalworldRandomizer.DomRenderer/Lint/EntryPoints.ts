/**
 * The modules that a host, a worker, the browser or a tool loads, as paths relative to the renderer folder, except
 * Lint/KnipConfig.ts, which knip counts as an entry point itself.
 */
export const EntryPoints: readonly string[] = [
    "BareWindow/host.ts",
    "Browser/host.ts",
    "Browser/icon-store.ts",
    "Browser/ServiceWorker/isolation-sw.ts",
    "eslint.config.ts",
    "Lint/Tests/CompilerCases.test.ts",
    "Lint/Tests/LayoutCases.test.ts",
    "Lint/Tests/ProjectCases.test.ts",
    "Lint/Tests/SettingsCases.test.ts",
    "Lint/Tests/SyntaxCases.test.ts",
    "PageReports/PageReporter.test.ts",
    "PageReports/ReportPage.ts",
    "Photino/host.ts",
    "Renderer/StartRenderer.ts",
    "RendererTests/DomRenderer.test.ts",
    "RendererTests/InputCapture.test.ts",
    "RendererTests/StartRenderer.test.ts",
    "RendererTests/StripAppliers.test.ts",
    "RendererTests/StripKeyboard.test.ts",
    "WireTests/Exchange.test.ts",
    "WireTests/ReportWriter.test.ts",
    "WireTests/UpdateReader.test.ts",
];