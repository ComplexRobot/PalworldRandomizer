/** A timer that waits for PassTime. */
interface IHeldTimer {
    /** The work of the timer. */
    readonly Act: () => void;

    /** The milliseconds from one time to the next, or null for a timer that ends after one. */
    readonly Every: number | null;

    /** The time at which it is due. */
    Due: number;
}

/**
 * Keeps each timer of a second or longer until PassTime lets its time pass. The shorter ones run as they are, because
 * .NET does not start without its own.
 */
export function HoldTimers(): void {
    const shortest = 1000;
    const held = new Map<unknown, IHeldTimer>();
    let now = 0;
    let lastId = 1e9;

    /** The held timer that is due next, with its number. */
    function Next(): readonly [unknown, IHeldTimer] | undefined {
        return [...held].sort(([, one], [, other]) => one.Due - other.Due)[0];
    }

    (["setTimeout", "setInterval"] as const).forEach(name => {
        window.Wrap<typeof name, Parameters<Window[typeof name]>, number>(window, name, (start, given) => {
            const [act, every = 0] = given;
            const values: readonly unknown[] = given.slice(2);

            if (every < shortest || typeof act === "string") {
                return start(...given);
            }

            // No timer of the browser gets so high a number.
            lastId++;
            held.set(lastId, {
                Every: name === "setInterval" ? every : null,
                Due: now + every,

                /** Does the work of the page. */
                Act() {
                    Reflect.apply(act, window, values);
                },
            });
            return lastId;
        });
    });

    (["clearTimeout", "clearInterval"] as const).forEach(name => {
        window.Wrap<typeof name, [id: number | undefined], unknown>(window, name, (clear, [id]) =>
            held.delete(id) || clear(id));
    });

    window.PassTime = milliseconds => {
        const until = now + milliseconds;

        for (let next = Next(); next !== undefined && next[1].Due <= until; next = Next()) {
            const [id, timer] = next;
            now = timer.Due;

            if (timer.Every === null) {
                held.delete(id);
            } else {
                timer.Due += timer.Every;
            }

            timer.Act();
        }

        now = until;
    };
}