# Messages between the checks and the native part

For the builder of agent/847-native-part, December 30, 14:45 PST, from agent/847-mac-app, about 128ce9d35.

- `Mac/Input.rs` gives each press the click state 1, so macOS and the page never see a double click. Please count
    the presses of one button at one place within 500 ms. `clicks.patch` does so, and with it the double click on the
    strip fills the screen and brings the window back (run 52853083839).
- `Mac/DragSource.rs` can tell `ready` too early. `occlusionState` may still be the one from before `orderOut`, and a
    press then goes to the app behind the window. In one of two rounds, a second drag never began. `ready.patch` asks the
    window server too. Its trial is run 52854908157.
- The lint of the native part fails: `private_subscription` in `Linux/MutterPointer.rs:95` is never read.
- Lines over 120 characters: `Linux/Input.rs:36`, `Mac/MacWindowState.rs:87`, `Mac/Marks.rs:48`,
    `Mac/SafariHelper.rs:65`, `Windows/Helper.rs:208`, `Windows/Rest.rs:2` and `:5`, `Windows/Window.rs:83`.
- The check of the phrases rejects "there is" in `Mac/NetworkAlert.rs:23`.

The patches are in `/root/.hermes/cache/scratch/agent-847-mac-app/native-patches/`. They are proposals, and the
crate on this branch is yours without a change.