// The input of macOS, sent where that of a mouse and a keyboard enters the system.
#import <Foundation/Foundation.h>

// Sends the steps, which spaces divide, and returns once the system took the last one:
// - m<left>,<top> moves the pointer to the point of the screen.
// - d<button> and u<button> press and release a button, 1 for the left, 2 for the middle and 3 for the right one.
// - k<code> and K<code> press and release the key of the code.
// - p<microseconds> waits.
void SendInput(NSString *steps);
