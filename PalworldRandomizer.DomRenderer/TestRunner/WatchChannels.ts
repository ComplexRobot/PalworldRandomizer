/**
 * Notes each channel that opens from now on, and returns the function that closes them. React opens one in some calls
 * of act and leaves it open, which would keep the process running.
 */
export function WatchChannels(): () => void {
    const channels: MessageChannel[] = [];
    globalThis.MessageChannel = class extends MessageChannel {
        /** Opens the channel. */
        public constructor() {
            super();
            channels.push(this);
        }
    };
    return () => {
        channels.splice(0).forEach(({ port1: port }) => {
            port.close();
        });
    };
}