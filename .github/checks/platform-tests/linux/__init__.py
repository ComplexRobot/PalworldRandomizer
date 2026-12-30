# The Linux driver of the platform tests, for the published desktop app and for Chrome and Firefox. Each runs as an X11
# client, on Xvfb with the window manager xfwm4. The driver sends real input through the X server's XTEST extension,
# reads the window's state from the properties the window manager keeps on the X server and reads the live controls from
# the AT-SPI accessibility bus.
