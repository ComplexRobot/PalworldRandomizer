import type { Shown } from "./Shown.ts";

/** The milliseconds after which a state that does not come counts as a failure. */
const _limit = 5_000;

/** The milliseconds in which a wait looks after each turn. Then it looks once in a frame and leaves the engine time. */
const _quickTime = 8;

/** Settles in the next turn of the event loop, without the least wait of a timer. */
export function Turn(): Promise<void> {
    return new Promise(done => {
        const { port1, port2 } = new MessageChannel();

        /** Closes the channel and settles. */
        port1.onmessage = () => {
            port1.close();
            done();
        };
        port2.postMessage(null);
    });
}

/** Settles once the engine laid out and drew what changed, and its observers told about it. */
export async function Frame(): Promise<void> {
    await new Promise(done => {
        requestAnimationFrame(done);
    });
    await Turn();
}

/** Settles after two frames, when all that an input started without a timer is done. */
export async function Rest(): Promise<void> {
    await Frame();
    await Frame();
}

/** What the look shows, or its error as a text while the page does not hold what it looks at. */
function TryLook(look: () => Shown): string {
    try {
        return String(look());
    } catch (error) {
        return String(error);
    }
}

/** Looks after each turn until the look shows what is wanted. Fails with both when it does not come in the time. */
export async function See(look: () => Shown, wanted: Shown, limit = _limit): Promise<void> {
    const start = performance.now();
    let shown = TryLook(look);

    while (shown !== String(wanted)) {
        const waited = performance.now() - start;

        if (waited > limit) {
            throw new Error(`wanted ${String(wanted)}\nsaw ${shown}`);
        }

        await (waited < _quickTime ? Turn() : Frame());
        shown = TryLook(look);
    }
}

/** The frames in a row without a change after which something that moves by itself came to rest. */
const _stillFrames = 5;

/** Waits until the look shows the same for several frames, as after the push of a finger. */
export async function Still(look: () => Shown): Promise<void> {
    let shown = TryLook(look);

    for (let frames = 0; frames < _stillFrames; frames++) {
        await Frame();
        const next = TryLook(look);

        if (next !== shown) {
            shown = next;
            frames = 0;
        }
    }
}

/** Fails when the look shows something else once all that is still on its way arrived. */
export async function Stays(look: () => Shown, wanted: Shown): Promise<void> {
    await Rest();
    const shown = TryLook(look);

    if (shown !== String(wanted)) {
        throw new Error(`wanted to keep ${String(wanted)}\nsaw ${shown}`);
    }
}