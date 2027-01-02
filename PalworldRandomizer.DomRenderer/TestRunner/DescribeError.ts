/** What the error says, with the errors that it holds or that caused it. */
export function DescribeError(error: unknown): string {
    if (!(error instanceof Error)) {
        return String(error);
    }

    const inner = error instanceof AggregateError ? error.errors.map(DescribeError) : [];
    const cause = error.cause === undefined ? [] : [`Caused by ${DescribeError(error.cause)}`];
    return [error.stack ?? error.message, ...inner, ...cause].join("\n");
}