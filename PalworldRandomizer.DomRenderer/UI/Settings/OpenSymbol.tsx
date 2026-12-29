import type { ReactNode } from "react";

/**
 * The symbol of a cut description, which tells that a click opens it: an arrow that leaves an upright line. The symbol
 * only decorates, and assistive technology skips it. SettingRow.css draws the strokes and the area behind them, whose
 * line lies around what the view box shows. A unit of the view box is a pixel at the standard text size, and the middle
 * of each stroke lies in the middle of a pixel, which keeps the stroke sharp.
 */
export function OpenSymbol(): ReactNode {
    return <span className="open-symbol" aria-hidden="true">
        <svg viewBox="1 1 15 14">
            <path d="M4.5 4v7M6.5 7.5h6M10 5l2.5 2.5L10 10" />
        </svg>
    </span>;
}