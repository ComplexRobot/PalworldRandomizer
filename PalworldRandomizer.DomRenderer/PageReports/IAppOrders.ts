/** Carries out the orders of the tests about what the app itself shows and saves, and answers each. */
export interface IAppOrders {
    /** Tells the state of the control of the name as the answer to the order. */
    TellControl(order: number, name: string): void;

    /** Puts the text into the entry of the name in the local storage of the page, and answers the order. */
    SaveText(order: number, name: string, text: string): void;
}