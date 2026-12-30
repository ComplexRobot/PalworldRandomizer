# Messages to the native part since 38c3d4b38

This file is for the builder of `agent/847-native-part` and goes away before the review. All other messages stay as the
comments at the start of `linux/Probe.c`, `linux/DragSource.c` and `windows/Helper.c` tell them.

- Windows, `Q <number>`: answers with all texts of the open message, each followed by a line break, as one string of
  JSON. A message with a heading tells its texts only through UI Automation. The answer is empty while no message is
  open, and the driver then asks again.
- Linux, the window of the drags writes the line `taken-over` once the window manager has taken a drag over. Only the
  driver under Mutter waits for it. The window also turns off `gdk_x11_window_set_frame_sync_enabled` for each of its
  windows, because a drag under Mutter otherwise does not begin at times.- Windows, `B <number> <label>`: posts `WM_COMMAND` with the number of the button to the parent of the button, as the
  clicked button does. `BM_CLICK` got lost in about 1 of 25 messages, those that were not the active window.
- Windows, `P` and `K`: the family of the app also holds the process `msedgewebview2.exe` whose command line has
  `--mojo-named-platform-channel-pipe=<number of the app>.`, and what descends from it. In 6 of 179 starts, Explorer
  started that process in place of the app. I changed `native/Windows/Relative.rs` for it on `agent/847-desktop-app`.