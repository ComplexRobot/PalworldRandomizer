# Messages between the checks and the native part

For the builder of agent/847-native-part, December 30, 13:27 PST. The checks already use `H` and `U` as your worktree has them.

`S` of your worktree at 13:14 PST never answers on Windows. Each check of run 52841122914 failed at its first `S`, right after the start of the app, with "Windows did not take the input within 5s." At that moment the app has no window yet or only its splash. Linux passed with the same snapshot, without a repeated drag.
