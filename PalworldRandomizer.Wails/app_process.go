package main

import (
	"encoding/json"
	"io"
	"os"
	"os/exec"
	"sync/atomic"
)

// frame is one line of the standard input or output of the app: the kind of the frame and the text it carries.
type frame struct {
	Kind string
	Text string
}

// appProcess is the app's .NET process, with one JSON frame a line on its standard input and output. It ends by itself
// once its standard input closes, also when this process dies.
type appProcess struct {
	command *exec.Cmd
	input   io.WriteCloser
	frames  *json.Decoder
	closing atomic.Bool
}

func startProcess() (*appProcess, error) {
	path, err := appPath()
	if err != nil {
		return nil, err
	}
	command := exec.Command(path)
	command.Stderr = os.Stderr
	input, err := command.StdinPipe()
	if err != nil {
		return nil, err
	}
	output, err := command.StdoutPipe()
	if err != nil {
		return nil, err
	}
	if err := command.Start(); err != nil {
		return nil, err
	}
	return &appProcess{command: command, input: input, frames: json.NewDecoder(output)}, nil
}

// read returns the next frame of the app, or an error once the app ended.
func (app *appProcess) read() (frame, error) {
	var next frame
	err := app.frames.Decode(&next)
	return next, err
}

// send hands the app a frame. A failure means that the app ended, which read tells.
func (app *appProcess) send(kind, text string) {
	_ = json.NewEncoder(app.input).Encode(frame{kind, text})
}

// close closes the standard input of the app and waits until it ended.
func (app *appProcess) close() {
	app.closing.Store(true)
	_ = app.input.Close()
	if !fault("app-process-stays") {
		_ = app.command.Wait()
	}
}
