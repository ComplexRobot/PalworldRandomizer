//go:build !one_file

package main

import (
	"os"
	"path/filepath"
)

// appPath names the executable of the app's .NET process, which lies beside this one.
func appPath() (string, error) {
	path, err := os.Executable()
	return filepath.Join(filepath.Dir(path), "PalworldRandomizer.AppProcess"+extension), err
}
