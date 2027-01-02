/** Adds the file input through which a test gives the page the files for ConnectCheck. Runs in the page. */
export function AddPicker(): void {
    const picker = document.createElement("input");
    picker.type = "file";
    picker.multiple = true;
    picker.id = window.PageNames.Picker;
    document.body.append(picker);
}