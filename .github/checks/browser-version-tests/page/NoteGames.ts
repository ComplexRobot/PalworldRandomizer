import type { IToldGame } from "./IToldGame.ts";

/**
 * Keeps the lists of each game that .NET tells, and the longest time for which the page stood still from the message on
 * until it had drawn some frames.
 */
export function NoteGames(): void {
    const measuredFrames = 15;

    /** Whether the value of a message is the end of a loading, which has the lists of the game. */
    function IsGame(value: unknown): value is Pick<IToldGame, "Lists"> {
        return typeof value === "object" && value !== null && "Kind" in value && value.Kind === "Ready";
    }

    /** Measures the pauses from the time on and keeps the longest one with the game. */
    function Measure(game: IToldGame, start: number): void {
        let last = start;
        let longest = 0;
        let frames = 0;

        /** Looks at the clock again as soon as the page is free. */
        function Look(): void {
            const now = performance.now();
            longest = Math.max(longest, now - last);
            last = now;

            if (frames < measuredFrames) {
                setTimeout(Look);
            } else {
                game.Pause = longest;
            }
        }

        /** Counts the frames. */
        function Draw(): void {
            frames++;

            if (frames < measuredFrames) {
                requestAnimationFrame(Draw);
            }
        }

        setTimeout(Look);
        requestAnimationFrame(Draw);
    }

    window.ToldGames = [];
    window.Wrap<"parse", Parameters<typeof JSON.parse>, unknown>(JSON, "parse", (parse, given) => {
        const start = performance.now();
        const value = parse(...given);

        if (IsGame(value)) {
            const game: IToldGame = { Lists: value.Lists, Pause: null };
            window.ToldGames.push(game);
            Measure(game, start);
        }

        return value;
    });
}