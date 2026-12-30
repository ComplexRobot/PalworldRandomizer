/** Makes the browser refuse every database, as one that blocks them, and counts how often. */
export function BlockDatabases(): void {
    window.RefusedDatabases = 0;
    IDBFactory.prototype.open = () => {
        window.RefusedDatabases++;
        throw new DOMException(window.PageNames.BlockedDatabase, "SecurityError");
    };
}