// A review trial of the check Abbreviations in names.
const MAX_RELOADS = 3;
const getHTTPSUrl = (path) => path.trim();
export const reloads = () => getHTTPSUrl(String(MAX_RELOADS));
