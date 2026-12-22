//go:build one_file

package main

import (
	_ "embed"
	"os"
	"path/filepath"
)

// The executable of the app's .NET process, which the build of the one-file form puts there.
//
//go:embed AppProcess/app
var appExecutable []byte

// appKey names the content of the packed executable. The build sets it.
var appKey string

// appPath names the executable of the app's .NET process, unpacked from this one at the first start of each version.
func appPath() (string, error) {
	path := filepath.Join(os.TempDir(), "PalworldRandomizer.AppProcess-"+appKey+extension)
	if _, err := os.Stat(path); err == nil {
		return path, nil
	}
	unfinished := path + ".unfinished"
	if err := os.WriteFile(unfinished, appExecutable, 0o700); err != nil {
		return "", err
	}
	endPhase("Unpacked")
	return path, os.Rename(unfinished, path)
}
