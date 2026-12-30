import type { IDotNetRuntime } from "./IDotNetRuntime.js";

/**
 * Ends .NET while the page creates it, at the message of a thread that comes after the runtime is ready and before the
 * page has it. Notes whether the page had the runtime then.
 */
export function EndStart(): void {
    let framework: Promise<Pick<IDotNetRuntime, "exit">> | null = null;

    /** Ends .NET. Its exit throws an error, as it does in each case. */
    async function End(): Promise<void> {
        const { exit } = await (framework ?? Promise.reject(new Error("No worker started.")));
        window.HadRuntime = window.getDotnetRuntime?.(0) !== undefined;

        try {
            exit(1, new Error("planted"));
        } catch (error: unknown) {
            console.debug(`The exit of .NET threw: ${String(error)}`);
        }
    }

    window.Worker = class extends Worker {
        /** Creates the worker and listens to it. */
        public constructor(...options: ConstructorParameters<typeof Worker>) {
            super(...options);
            framework ??= import(new URL("_framework/dotnet.js", document.baseURI).href);
            this.addEventListener("message", (event: MessageEvent<unknown>) => {
                if (JSON.stringify(event.data ?? null).includes("\"monoCmd\":\"ioStarted\"")) {
                    End().catch(reportError);
                }
            });
        }
    };
}