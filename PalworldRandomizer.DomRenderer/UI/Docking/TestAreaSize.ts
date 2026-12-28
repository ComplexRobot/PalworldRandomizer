import { act } from "@testing-library/react";
import { AddObserver } from "../Shared/TestObserver.ts";
import { SetRem, TestRem } from "./TestRem.ts";

/**
 * The width and the height in rem of an area with docked parts, such as a page, that has no room for all its parts and
 * so shows its panels as strips.
 */
export const SmallPage = [30, 50] as const;

/**
 * Gives the page a ResizeObserver that reports no size by itself, since jsdom lays nothing out, and returns the
 * function that reports the width and the height in rem to each observer.
 */
export function AddAreaSizes(): (width: number, height: number) => void {
    const report = AddObserver();
    SetRem();
    return (width, height) => {
        act(() => {
            report(new DOMRect(0, 0, width * TestRem, height * TestRem));
        });
    };
}