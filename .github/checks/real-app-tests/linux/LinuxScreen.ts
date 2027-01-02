import { type ChildProcess, execFileSync, spawn, spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readdirSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { Readable } from "node:stream";
import { Limits } from "../driver/Limits.ts";
import { LookFor } from "../driver/Waits.ts";
import type { WindowManager } from "./WindowManager.ts";

/** What manages the windows of a screen, which is nothing for apps that get no input. */
type ScreenManager = WindowManager | "None";

/** The size of each screen. */
const _size = "1280x800";

/**
 * The settings of xfwm4 that keep a window that is dragged to an edge of the screen on its workspace. Only then it
 * fills that half of the screen.
 */
const _xfwm4Settings = `<?xml version="1.0" encoding="UTF-8"?>
<channel name="xfwm4" version="1.0">
    <property name="general" type="empty"><property name="wrap_windows" type="bool" value="false"/></property>
</channel>
`;

/** The settings with which Mutter fills half of the screen with a window that is dragged to its edge, as GNOME does. */
const _mutterSettings = "[org/gnome/mutter]\nedge-tiling=true\n";

/** The session bus. The services of the desktop that it starts write many lines into its output. */
const _bus = "dbus-daemon";

/** The program of Mutter, which also writes the name of its display. */
const _mutter = "mutter";

/** A screen of its own with a session bus, on which apps run as clients of X11. */
export class LinuxScreen {
    /** What Environment gives. */
    private readonly _environment: NodeJS.ProcessEnv;

    /** What manages the windows. */
    private readonly _manager: ScreenManager;

    /** The folder with the settings and the sockets of the session. */
    private readonly _folder: string;

    /** The programs of the session. */
    private readonly _programs: ChildProcess[] = [];

    /** What each of the programs wrote, and its end, by its name. */
    private readonly _output = new Map<string, string>();

    /** Keeps the window manager and makes the folder of the session in the given one. */
    private constructor(manager: ScreenManager, folder: string) {
        this._manager = manager;
        this._folder = mkdtempSync(Path.join(folder, "screen-"));
        this._environment = { ...process.env, GDK_BACKEND: "x11", NO_AT_BRIDGE: "1", XDG_CONFIG_HOME: this._folder,
            XDG_RUNTIME_DIR: this._folder };
    }

    /** Opens a screen with the window manager, whose session keeps its files in the folder. */
    public static async Open(manager: ScreenManager, folder: string): Promise<LinuxScreen> {
        const screen = new LinuxScreen(manager, folder);

        try {
            await screen.Start();
        } catch (error: unknown) {
            screen.Close();
            const output = screen.OutputOf([...screen._output.keys()]);
            throw new Error(`the session with ${manager} did not start. Its programs wrote:\n${output}`,
                { cause: error });
        }

        return screen;
    }

    /** The variables that put a program on the screen. */
    public get Environment(): Readonly<NodeJS.ProcessEnv> {
        return this._environment;
    }

    /** What the X server and the window manager wrote, and their ends. */
    public get Output(): string {
        return this.OutputOf([...this._output.keys()].filter(name => name !== _bus));
    }

    /** Ends the programs of the session. */
    public Close(): void {
        this._programs.toReversed().forEach(program => {
            program.kill("SIGKILL");
        });
    }

    /** Starts the bus, the X server and the window manager. */
    private async Start(): Promise<void> {
        const [, bus] = this.Run(_bus, ["--session", "--nofork", "--print-address=3"]);
        this._environment.DBUS_SESSION_BUS_ADDRESS = await this.Read("the session bus", bus);

        if (this._manager === "Mutter") {
            await this.StartMutter();
        } else {
            // Without -noreset, the server closes for a moment whenever its last client leaves it.
            const [, display] = this.Run("Xvfb", ["-displayfd", "3", "-screen", "0", `${_size}x24`, "-nolisten", "tcp",
                "-noreset"]);
            this._environment.DISPLAY = `:${await this.Read("the X server", display)}`;
        }

        if (this._manager === "xfwm4") {
            const settings = Path.join(this._folder, "xfce4", "xfconf", "xfce-perchannel-xml");
            mkdirSync(settings, { recursive: true });
            writeFileSync(Path.join(settings, "xfwm4.xml"), _xfwm4Settings);
            this.Run("xfwm4", ["--compositor=off"]);
        }

        if (this._manager !== "None") {
            await this.WaitForManager();
        }

        // Without a change with a time that xfwm4 hears of, the first window stays without the keys about once in 100
        // sessions. xfwm4 probably gives them for the time of the last event, and X11 refuses too early a time.
        if (this._manager === "xfwm4") {
            execFileSync("xprop", ["-root", "-format", "_REAL_APP_TESTS", "8s", "-set", "_REAL_APP_TESTS", "ready"],
                { env: this._environment, timeout: Limits.Step });
        }
    }

    /** Starts Mutter without a monitor, and waits for the display of its Xwayland and the file with the key to it. */
    private async StartMutter(): Promise<void> {
        const settings = Path.join(this._folder, "glib-2.0", "settings");
        mkdirSync(settings, { recursive: true });
        writeFileSync(Path.join(settings, "keyfile"), _mutterSettings);
        this._environment.GSETTINGS_BACKEND = "keyfile";
        this.Run(_mutter, ["--headless", "--wayland", "--virtual-monitor", _size]);
        this._environment.DISPLAY = await LookFor("the display of Xwayland", () =>
            /Using public X11 display (:\d+),/.exec(this._output.get(_mutter) ?? "")?.[1], () => "", Limits.Load);
        this._environment.XAUTHORITY = await LookFor("the key to the display", () => {
            const name = readdirSync(this._folder).find(file => file.startsWith(".mutter-Xwaylandauth."));
            return name === undefined ? null : Path.join(this._folder, name);
        }, () => "", Limits.Load);
    }

    /**
     * Waits until the window manager took the screen. A window that opens before xfwm4 also named the window with the
     * keys, none at first, can stay without them. Mutter names none before the first window.
     */
    private async WaitForManager(): Promise<void> {
        await LookFor(`${this._manager} on the screen`, () => {
            const { stdout } = spawnSync("xprop", ["-root", "_NET_SUPPORTING_WM_CHECK", "_NET_ACTIVE_WINDOW"],
                { env: this._environment, encoding: "utf8", timeout: Limits.Step });
            return stdout.split("window id").length > (this._manager === "xfwm4" ? 2 : 1);
        }, () => "", Limits.Load);
    }

    /** Starts the program, whose third stream the driver can read, and keeps what it writes. */
    private Run(name: string, values: readonly string[]): readonly [ChildProcess, Readable] {
        const program = spawn(name, values, { env: this._environment, stdio: ["ignore", "pipe", "pipe", "pipe"] });
        const [, output, errors, extra] = program.stdio;
        this._programs.push(program);
        this._output.set(name, "");
        program.on("error", error => {
            this.Keep(name, `${String(error)}\n`);
        });
        program.on("exit", (code, signal) => {
            this.Keep(name, `It ended with ${String(code ?? signal)}.\n`);
        });

        if (!(output instanceof Readable && errors instanceof Readable && extra instanceof Readable)) {
            throw new Error(`${name} has no streams for what it writes.`);
        }

        [output, errors].forEach(stream => stream.on("data", (text: Buffer) => {
            this.Keep(name, text.toString());
        }));

        return [program, extra];
    }

    /** Keeps what the program of the name wrote. */
    private Keep(name: string, text: string): void {
        this._output.set(name, `${this._output.get(name) ?? ""}${text}`);
    }

    /** What the programs of the names wrote, below the name of each. */
    private OutputOf(names: readonly string[]): string {
        return names.map(name => `${name} wrote:\n${this._output.get(name) ?? ""}`).join("\n");
    }

    /** The first line that the program writes to the stream. */
    private async Read(what: string, stream: Readable): Promise<string> {
        const answer = { Text: "" };
        stream.on("data", (text: Buffer) => {
            answer.Text += text.toString();
        });
        return LookFor(what, () => {
            const [line, rest] = answer.Text.split("\n");
            return rest === undefined ? null : line;
        }, () => "", Limits.Load);
    }
}