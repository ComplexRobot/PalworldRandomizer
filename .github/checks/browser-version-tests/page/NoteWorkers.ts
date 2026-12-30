import type { IThreadMessage } from "./IThreadMessage.js";

/**
 * Counts the threads that the page starts and the load messages that reach a worker, and notes the messages that the
 * app keeps from a worker, to which it gives a postMessage of its own while .NET loads it.
 */
export function NoteWorkers(): void {
    /** Sends a message to a worker, as postMessage does. */
    type Send = (message: unknown, ...options: unknown[]) => void;

    /** The arguments of postMessage. */
    type Sent = Parameters<Worker["postMessage"]>;

    /** The part of the message to a worker under the name, or undefined. */
    function PartOf(message: unknown, name: keyof IThreadMessage): unknown {
        return typeof message === "object" && message !== null ? Reflect.get(message, name) : undefined;
    }

    /** Whether the message is the one with which Emscripten has a worker load .NET. */
    function IsLoad(message: unknown): boolean {
        return PartOf(message, "wasmModule") instanceof WebAssembly.Module;
    }

    window.WorkerMessages = { Threads: 0, Loads: 0, Kept: [] };
    const { prototype } = Worker;
    window.Wrap<"postMessage", Sent, unknown>(prototype, "postMessage", (send, given) => {
        const message: unknown = given[0];
        window.WorkerMessages.Threads += PartOf(message, "start_routine") === undefined ? 0 : 1;
        window.WorkerMessages.Loads += IsLoad(message) ? 1 : 0;
        send(...given);
    });
    const counting = Object.getOwnPropertyDescriptor(prototype, "postMessage");
    Object.defineProperty(prototype, "postMessage", {
        /** Gives the function of the browser, which counts. */
        get() {
            const send: unknown = counting?.value;
            return send;
        },

        /** Takes the function of the app for this worker, and notes what it gets. */
        set(this: Worker, own: Send) {
            const kept: boolean[] = [];
            window.WorkerMessages.Kept.push(kept);
            Object.defineProperty(this, "postMessage", {
                configurable: true,

                /** Notes the message and hands it to the app. */
                value(...given: Parameters<Send>) {
                    kept.push(IsLoad(given[0]));
                    own(...given);
                },
            });
        },
    });
}