# The Linux driver of the platform tests. The app runs as an X11 client, on Xvfb with the window manager xfwm4 or on
# the Xwayland of GNOME's compositor mutter. The driver sends real input through the X server's XTEST extension, reads
# the app window's state from the properties the window manager keeps on the X server, reads the live controls from
# the AT-SPI accessibility bus, runs the published desktop app as a process and opens another app's window with
# xmessage. linux.desktop_cases runs the shared cases on the desktop app through it.
