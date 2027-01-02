import {
    IsNumber, IsText, type MessageFields, ValueOf,
} from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { OpenOrders } from "./OpenOrders.ts";

/** The answer to an order in the fields. Throws for one with a missing or a wrong field. */
export function ReadAnswer(fields: MessageFields): Parameters<OpenOrders["Take"]>[0] {
    const number = ValueOf(fields, "Id", IsNumber);
    return "Error" in fields ? { Id: number, Error: ValueOf(fields, "Error", IsText) }
        : { Id: number, Value: ValueOf(fields, "Value", IsText) };
}