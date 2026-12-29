import type { ReactNode } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf } from "../Texts/Texts.ts";
import { OrderName } from "./FilterTexts.ts";
import type { IMemberTools } from "./IMemberTools.ts";

/** The control for the order of a list: a dropdown with the orders, and a button that turns the chosen one around. */
export function OrderControl(properties: IMemberTools): ReactNode {
    const { Query: { Order: current, IsReversed: isReversed }, Texts: texts, OnChange: onChange } = properties;
    const { Orders: orders } = properties.Facts;
    const reverseName = TextOf(texts, "ReverseOrderName");
    return <div className="order-control">
        <select className="select-box" aria-label={TextOf(texts, "OrderName")} value={current} onChange={event => {
            orders.filter(order => order === event.target.value).forEach(order => {
                onChange({ Order: order });
            });
        }}>
            {orders.map(order => <option key={order} value={order}>
                {OrderName(order, properties.Words, texts)}
            </option>)}
        </select>
        <button type="button" role="checkbox" className="flat-button framed-button reverse-button"
            aria-label={reverseName} aria-checked={isReversed} title={reverseName} onClick={() => {
                onChange({ IsReversed: !isReversed });
            }}>
            <SymbolText Name="ArrowLeft" />
        </button>
    </div>;
}