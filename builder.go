package main

import (
	"crypto/sha256"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
)

// The same executable is the bootstrapper in portable/ and the MCP client
// in a generated bundle. Neither path needs a system Python installation.
func builder(args []string) error {
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	kit := filepath.Dir(exe)
	name := "runtime-" + runtime.GOARCH + ".tar.gz"
	archive := filepath.Join(kit, name)
	sums, err := os.ReadFile(filepath.Join(kit, "SHA256SUMS"))
	if err != nil {
		return err
	}
	f, err := os.Open(archive)
	if err != nil {
		return err
	}
	digest := sha256.New()
	_, err = io.Copy(digest, f)
	f.Close()
	if err != nil {
		return err
	}
	if !strings.Contains("\n"+string(sums), fmt.Sprintf("\n%x  %s\n", digest.Sum(nil), name)) {
		return errors.New("portable runtime checksum mismatch")
	}
	dir, err := os.MkdirTemp("", "mcp-pack-builder-*")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)
	if err := unpack(archive, dir); err != nil {
		return err
	}
	python := filepath.Join(dir, "python", "bin", "python3.12")
	opts := []string{"-I", "-B", "-S", filepath.Join(filepath.Dir(kit), "pack.py")}
	return runAttached(exec.Command(python, append(opts, args...)...))
}

// An attached child owns its diagnostics. Let deferred cleanup run before
// main propagates its status, including ExitCode() == -1 for a signal.
type attachedExit struct{ *exec.ExitError }

func runAttached(cmd *exec.Cmd) error {
	cmd.Stdin, cmd.Stdout, cmd.Stderr = os.Stdin, os.Stdout, os.Stderr
	err := cmd.Run()
	if exit, ok := err.(*exec.ExitError); ok {
		return attachedExit{exit}
	}
	return err
}
