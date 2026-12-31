/** Notes in the log that the stream to a helper broke. The next order to the helper fails and says so. */
export function LogLostHelper(error: Error): void {
    console.log(`A helper takes no more orders: ${error.message}`);
}