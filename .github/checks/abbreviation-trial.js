// A trial of the check Abbreviations in names.
const rawCSVText = "NPCName";
const itemID = rawCSVText.length;
const itemIDs = [itemID];
const NPCID = JSON.parse("2");
export class CSVReader {
    showOKButton(ioStream, UIColor) {
        return encodeURIComponent(ioStream + UIColor) + itemIDs.length + NPCID;
    }
}
