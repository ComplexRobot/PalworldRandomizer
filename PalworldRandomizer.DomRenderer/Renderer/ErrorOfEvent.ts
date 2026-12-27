/** The error that an event of the window tells, or its message where the browser gives no error. */
export function ErrorOfEvent(event: Pick<ErrorEvent, "error" | "message">): unknown {
    return event.error ?? event.message;
}