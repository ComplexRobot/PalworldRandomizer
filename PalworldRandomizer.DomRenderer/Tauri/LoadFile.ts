import { MillisecondsPerSecond } from "../Renderer/MillisecondsPerSecond.ts";
import { DotNetSetupError } from "./DotNetSetupError.ts";
import type { FetchFile } from "./FetchFile.js";

/** The milliseconds without any data after which a download counts as cut off. */
export const LongestSilence = 30_000;

/** The number of percent in a whole. */
const _whole = 100;

/** A limit on the time in which nothing arrives, which aborts its signal at the end. */
class SilenceLimit {
    /** Aborts the signal. */
    private readonly _controller = new AbortController();

    /** The timer that runs since the last data. */
    private _timer: ReturnType<typeof setTimeout> | undefined;

    /** The signal that aborts once nothing arrived for LongestSilence. */
    public get Signal(): AbortSignal {
        return this._controller.signal;
    }

    /** Starts the time anew. */
    public Restart(): void {
        this.Stop();
        this._timer = setTimeout(() => {
            this._controller.abort();
        }, LongestSilence);
    }

    /** Ends the limit. */
    public Stop(): void {
        clearTimeout(this._timer);
    }
}

/** Passes the data of the answer on, and tells for each piece of it how many bytes arrived so far. */
function CountBytes(response: Response, arrived: (bytes: number) => void): BodyInit | null {
    let bytes = 0;
    return response.body?.pipeThrough(new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>({
        /** Counts the piece and passes it on. */
        transform(piece, controller) {
            bytes += piece.byteLength;
            arrived(bytes);
            controller.enqueue(piece);
        },
    })) ?? null;
}

/**
 * Loads the file at the address, and tells after each piece of it the part that arrived, in percent, or null when the
 * server did not give the size. Throws a DotNetSetupError when the server is not reached, falls silent or refuses.
 */
export async function LoadFile(fetchFile: FetchFile, address: string,
    progressed: (percent: number | null) => void): Promise<ArrayBuffer> {
    const silence = new SilenceLimit();
    silence.Restart();

    try {
        const response = await fetchFile(address, { signal: silence.Signal });

        if (!response.ok) {
            throw new DotNetSetupError("BadAnswer", `${address} answered with the status ${String(response.status)}`);
        }

        const size = Number(response.headers.get("content-length"));
        const body = CountBytes(response, bytes => {
            silence.Restart();
            progressed(size > 0 ? Math.floor(bytes * _whole / size) : null);
        });
        return await new Response(body).arrayBuffer();
    } catch (error: unknown) {
        const seconds = String(LongestSilence / MillisecondsPerSecond);
        const details = silence.Signal.aborted ? `${address} sent nothing for ${seconds} seconds` : error;
        throw error instanceof DotNetSetupError ? error : new DotNetSetupError("NoConnection", details);
    } finally {
        silence.Stop();
    }
}