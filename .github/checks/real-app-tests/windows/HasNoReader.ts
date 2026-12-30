/** Takes the error of a stream to a helper that ended. The next order to the helper fails and says so. */
export function HasNoReader(error: Error): void {
    console.log(`A helper takes no more orders: ${error.message}`);
}