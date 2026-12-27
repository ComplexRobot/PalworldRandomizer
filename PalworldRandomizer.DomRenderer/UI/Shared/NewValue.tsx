import { useEffectEvent, useLayoutEffect, useRef } from "react";

/** Calls act once the page shows the drawing with another value than the one that it answered last. */
export function useNewValue(value: unknown, act: () => void): void {
    const answered = useRef(value);
    const answer = useEffectEvent(act);
    useLayoutEffect(() => {
        if (answered.current !== value) {
            answered.current = value;
            answer();
        }
    }, [value]);
}