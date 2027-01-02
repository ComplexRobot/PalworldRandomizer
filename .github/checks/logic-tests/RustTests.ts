// Usage: node .github/checks/logic-tests/RustTests.ts. Runs the tests of .github/checks/rust-tests on the modules of
// the desktop host that need no window, and fails when one does not pass. rustc compiles them without Tauri, which
// takes over a minute to compile.
import { execFileSync, spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import Path from "node:path";
import { FailedTests } from "./FailedTests.ts";
import { ReportLogic } from "./ReportLogic.ts";
import { RetryFailed } from "./RetryFailed.ts";

/** The folder with the tests. */
const _tests = ".github/checks/rust-tests";

/** The folder with the modules. */
const _modules = "PalworldRandomizer.Desktop";

/** The folders with the modules and their tests. */
const _sources: readonly string[] = [_modules, _tests];

/** The root of the crate, which names each module. */
const _root = "HostTests.rs";

/** The program with the tests, whose name Windows needs. */
const _program = "HostTests.exe";

/** The crate from which the modules take the function for the error log. In the tests it writes to the console. */
const _logCrate = "pub mod log { pub use std::eprintln as error; }";

/** The settings of the host for Cargo, which rustc does not read. */
const _settings = readFileSync(Path.join(_modules, "Cargo.toml"), "utf8");

/** The options of rustc for the edition of the host. */
const _edition: readonly string[] =
    [..._settings.matchAll(/^edition = "(\w+)"$/gm)].map(([, edition = ""]) => `--edition=${edition}`);

/** The part of the settings with the lints of rustc. */
const [_lintSettings = ""] = /^\[lints\.rust\]$[^[]*/m.exec(_settings) ?? [];

/** The options of rustc for the lints of the host. Every warning fails. */
const _lints: readonly string[] = ["--deny=warnings",
    ...[..._lintSettings.matchAll(/^(\w+) = "(\w+)"$/gm)].map(([, lint = "", level = ""]) => `--${level}=${lint}`)];

/** The milliseconds after which rustc and the program with the tests each count as hung. */
const _timeLimit = 120_000;

/** The exit code of the program when a test failed. */
const _failed = 101;

/** Fails for a file with tests that the root does not name, because its tests would not run. */
function CheckModules(): void {
    const root = readFileSync(Path.join(_tests, _root), "utf8").split("\n");
    const left = readdirSync(_tests).filter(name => name !== _root && !root.includes(`mod ${Path.parse(name).name};`));

    if (left.length > 0) {
        throw new Error(`${_root} does not name these modules, so their tests would not run: ${left.join(", ")}.`);
    }
}

/** Compiles the modules with their tests in the folder. */
function Compile(folder: string): void {
    _sources.forEach(source => {
        readdirSync(source).filter(name => name.endsWith(".rs")).forEach(name => {
            cpSync(Path.join(source, name), Path.join(folder, name));
        });
    });
    execFileSync("rustc", [..._edition, "--crate-type=lib", "--crate-name=tauri_plugin_log", "-"],
        { cwd: folder, input: _logCrate, stdio: ["pipe", "inherit", "inherit"], timeout: _timeLimit });
    execFileSync("rustc", [..._edition, ..._lints, "--test", "-L.", "--extern=tauri_plugin_log", "-o", _program, _root],
        { cwd: folder, stdio: "inherit", timeout: _timeLimit });
}

/**
 * Runs the program in the folder with the options, there where the tests find their own source files. Returns why each
 * test failed, or null when it passed.
 */
function RunTests(folder: string, ...options: readonly string[]): ReadonlyMap<string, string | null> {
    const { signal, status, stdout } = spawnSync(Path.join(folder, _program), options,
        { cwd: folder, encoding: "utf8", maxBuffer: Infinity, timeout: _timeLimit });
    const failures = new Map([...stdout.matchAll(/^test (\S+) \.\.\. (ok|FAILED)$/gm)].map(([, name = "", result]) => {
        const [, output = ""] = stdout.split(`---- ${name} stdout ----\n`);
        return [name, result === "ok" ? null : output.split(/^(?:---- |failures:$)/m)[0] ?? ""] as const;
    }));
    const expected = FailedTests(failures) === null ? 0 : _failed;

    if (status !== expected) {
        throw new Error(`The program with the Rust tests ended with ${signal ?? String(status)}.\n${stdout}`);
    }

    if (!stdout.includes(`running ${String(failures.size)} test`)) {
        throw new Error(`The program with the Rust tests did not tell the result of each test.\n${stdout}`);
    }

    return failures;
}

CheckModules();
const _folder = mkdtempSync(Path.join(tmpdir(), "rust-tests-"));
Compile(_folder);
ReportLogic("Rust", RetryFailed(RunTests(_folder), name => RunTests(_folder, "--exact", name).get(name)));