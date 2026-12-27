import { type RefObject, useLayoutEffect, useState } from "react";
import { flushSync } from "react-dom";
import type { IAreaSize } from "./IAreaSize.ts";

/** The size in rem of the rectangle, whose sides are in pixels. */
function InRem(rectangle: DOMRectReadOnly): IAreaSize {
    const rem = Number.parseFloat(getComputedStyle(document.documentElement).fontSize);
    return { Width: rectangle.width / rem, Height: rectangle.height / rem };
}

/**
 * The size of the element now, or null until the browser has laid it out. The component draws each new size before the
 * browser paints it. The element must not take its size from what it holds, or the browser reports an error.
 */
export function useAreaSize(element: RefObject<HTMLElement | null>): IAreaSize | null {
    const [size, setSize] = useState<IAreaSize | null>(null);
    useLayoutEffect(() => {
        if (element.current === null) {
            return undefined;
        }

        const observer = new ResizeObserver(entries => {
            entries.forEach(entry => {
                flushSync(() => {
                    setSize(InRem(entry.contentRect));
                });
            });
        });
        observer.observe(element.current);
        return () => {
            observer.disconnect();
        };
    }, [element]);
    return size;
}