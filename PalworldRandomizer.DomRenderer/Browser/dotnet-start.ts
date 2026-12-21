import type * as entryModule from "./renderer/Renderer/StartRenderer.js";

/** The calls of this script that the app's [JSImport] methods make. */
interface IHostCalls {
    /** Starts the renderer with the app's calls that take a report, answer a query and log an error of the renderer. */
    Start(send: (message: string) => void, ask: (message: string) => string, fail: (text: string) => void): void;

    /** Applies the update in the text of an update message, and settles once it did. */
    Apply(message: string): Promise<void>;
}

/** The number of Web Workers that the .NET runtime starts for its threads before the app runs. */
const _threadPoolSize = 16;

/**
 * The mode of the .NET runtime that lets this page's thread call C# and wait for the answer, as the renderer's queries
 * need, and throws on a blocking wait inside such a call.
 */
const _threadBlockingMode = "ThrowWhenBlockingWait";

/** The name of the module under which the app's [JSImport] methods find the calls of this script. */
const _hostModule = "host";

/**
 * The text of an error for the app's error log: its text, followed by its stack where it has one. The stack of V8
 * starts with the text, and those of WebKit and Gecko leave it out.
 */
export function ErrorText(error: unknown): string {
    const text = String(error);
    const stack = error instanceof Error ? error.stack : undefined;

    if (stack === undefined) {
        return text;
    }

    return stack.startsWith(text) ? stack : `${text}\n${stack}`;
}

/**
 * The calls of this script that the app makes: the start of the renderer in this page, whose errors the app logs, and
 * the update that the started renderer applies. The update returns a promise, which lets the app's thread go on before
 * it runs, so that the app may hand one over inside a call that this page's thread made to it.
 */
function HostCalls(start: typeof entryModule.StartRenderer): IHostCalls {
    let apply: ReturnType<typeof entryModule.StartRenderer> | undefined;
    return {
        Start(send, ask, fail) {
            apply = start(document, {
                Send: send,
                Ask: ask,
                Fail(error) {
                    fail(ErrorText(error));
                },
            });
        },
        Apply(message) {
            if (apply === undefined) {
                return Promise.reject(new Error("The app applied an update before it started the renderer."));
            }

            apply(message);
            return Promise.resolve();
        },
    };
}

/**
 * Starts the .NET runtime, gives the app the calls of this script with the renderer's start and runs the app's main
 * assembly with the address of the page as its argument.
 */
export async function RunDotnet(): Promise<void> {
    const { dotnet } = await import("./_framework/dotnet.js");
    const renderer = await import("./renderer/Renderer/StartRenderer.js");
    const runtime = await dotnet
        .withDiagnosticTracing(false)
        .withApplicationArgumentsFromQuery()
        .withConfig({ pthreadPoolInitialSize: _threadPoolSize, jsThreadBlockingMode: _threadBlockingMode })
        .create();
    runtime.setModuleImports(_hostModule, HostCalls(renderer.StartRenderer));
    await runtime.runMain(runtime.getConfig().mainAssemblyName, [location.href]);
}