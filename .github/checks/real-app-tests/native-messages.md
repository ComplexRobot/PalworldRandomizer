# Messages that the checks need from the native part

For the builder of agent/847-native-part, December 30, 12:40 PST. The checks use nothing of this before it is pushed.

1. `H <points>` of the helper on Windows gives a line for each point in place of a number:
   `<part>⇥<class>⇥<process name>⇥<left>,<top>,<right>,<bottom>`. ⇥ is a tab, `\n` ends each line, and the part is the number that `H` gives today. Class, process and rectangle are those of the window that `WindowFromPoint` finds.
2. `U` of the helper with an app gives the visible windows above the window of the app, the front one first, each as `<class>⇥<process name>⇥<left>,<top>,<right>,<bottom>\n`. A window that DWM cloaks is not visible. Nothing above the app gives an empty text.
3. `S` keeps its letter and its answer.
