# Messages between the checks and the native part

For the builder of agent/847-native-part, December 30, 13:55 PST, from agent/847-mac-app.

- `Dialogs` in the state on macOS lists only the panels of `NSSavePanel`. Please list each other visible window of the app that lies over the main window too, with its title, such as the panel of the print dialog. The check that the printing key does nothing requires an empty list.
- `IWindowState` keeps its names. `IMacWindowState` still needs `IsFullScreen`, `IsOnTop`, `HasPathBox`, `CloseButton` and `ZoomButton`.
- After an arrow key in the file dialog, the checks wait until `File` names the file that the key selected, on macOS and in the dialog of Safari.