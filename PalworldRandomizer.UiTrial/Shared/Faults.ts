/** The planted fault that the address names, for the proof that each check of the trial can fail. */
export const plantedFault = new URLSearchParams(window.location.search).get("fault") ?? "";

/** Blocks the page for the time in milliseconds. */
function Block(time: number): void {
    const end = performance.now() + time;

    while (performance.now() < end) {
        // The page stands still.
    }
}

/** Plants the fault that the address names. */
export function PlantFault(): void {
    /** Stops the event before the page sees it. */
    function Swallow(event: Event): void {
        event.preventDefault();
        event.stopImmediatePropagation();
    }

    switch (plantedFault) {
        case "drag":
            window.addEventListener("dragstart", Swallow, true);
            for (const name of ["pointermove", "mousemove"] as const) {
                window.addEventListener(name, event => {
                    if (event.buttons !== 0) {
                        event.stopImmediatePropagation();
                    }
                }, true);
            }

            break;
        case "keys":
            window.addEventListener("keydown", event => {
                if (event.key !== "F8") {
                    Swallow(event);
                }
            }, true);
            break;
        case "slow":
            window.addEventListener("scroll", () => {
                Block(700);
            }, true);
            window.addEventListener("input", () => {
                Block(700);
            }, true);
            break;
        default:
            break;
    }
}
