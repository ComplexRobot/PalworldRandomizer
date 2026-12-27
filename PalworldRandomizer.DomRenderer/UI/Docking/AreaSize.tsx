import { type RefObject, useLayoutEffect, useState } from "react";
import { flushSync } from "react-dom";
import type { IAreaSize } from "./IAreaSize.ts";
import { SizeInRem } from "./Rem.ts";

/**
 * The size of the element now, or null until the element is in the page. The component draws each new size before the
 * browser paints it. An element that does not show keeps the size that it had. The element must not take its size
 * from what it holds, or the browser reports an error.
 */
export function useAreaSize(elementRef: RefObject<HTMLElement | null>): IAreaSize | null {
    const [size, setSize] = useState<IAreaSize | null>(null);
    useLayoutEffect(() => {
        if (elementRef.current === null) {
            return undefined;
        }

        setSize(SizeInRem(elementRef.current.getBoundingClientRect()));
        const observer = new ResizeObserver(entries => {
            entries.forEach(entry => {
                const now = SizeInRem(entry.contentRect);

                if (now !== null) {
                    flushSync(() => {
                        setSize(now);
                    });
                }
            });
        });
        observer.observe(elementRef.current);
        return () => {
            observer.disconnect();
        };
    }, [elementRef]);
    return size;
}