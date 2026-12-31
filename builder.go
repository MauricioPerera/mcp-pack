package main

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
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
	var archiveBytes []byte
	if builderRuntimeProfile == "no-berkeley-db-v1" {
		name = "runtime-no-bdb-v1-" + runtime.GOARCH + ".tar.gz"
		archiveBytes, err = loadNoBDBProfile(kit, name)
		if err != nil {
			return err
		}
	} else if builderRuntimeProfile != "" {
		return fmt.Errorf("unsupported bootstrap profile %q", builderRuntimeProfile)
	} else {
		sums, err := os.ReadFile(filepath.Join(kit, "SHA256SUMS"))
		if err != nil {
			return err
		}
		f, err := os.Open(filepath.Join(kit, name))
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
	}
	dir, err := os.MkdirTemp("", "mcp-pack-builder-*")
	if err != nil {
		return err
	}
	defer os.RemoveAll(dir)
	if builderRuntimeProfile == "no-berkeley-db-v1" {
		err = unpackReader(bytes.NewReader(archiveBytes), dir)
	} else {
		err = unpack(filepath.Join(kit, name), dir)
	}
	if err != nil {
		return err
	}
	python := filepath.Join(dir, "python", "bin", "python3.12")
	opts := []string{"-I", "-B", "-S", filepath.Join(filepath.Dir(kit), "pack.py")}
	return runAttached(exec.Command(python, append(opts, args...)...))
}

// loadNoBDBProfile verifies metadata and returns the exact bytes to extract.
// The checksum file is part of the trusted, versioned kit, not an external signature.
func loadNoBDBProfile(kit, filename string) ([]byte, error) {
	expected := "runtime-no-bdb-v1-" + runtime.GOARCH + ".tar.gz"
	if filename != expected {
		return nil, errors.New("no-BDB profile architecture mismatch")
	}
	sums, err := os.ReadFile(filepath.Join(kit, "SHA256SUMS"))
	if err != nil {
		return nil, fmt.Errorf("no-BDB profile: SHA256SUMS unavailable: %w", err)
	}
	entries := map[string]string{}
	for _, line := range strings.Split(strings.TrimSuffix(string(sums), "\n"), "\n") {
		digest, name, ok := strings.Cut(line, "  ")
		_, hexErr := hex.DecodeString(digest)
		if !ok || len(digest) != 64 || hexErr != nil || name == "" || entries[name] != "" {
			return nil, errors.New("no-BDB profile invalid or duplicate checksum entry")
		}
		entries[name] = digest
	}
	readChecked := func(name string) ([]byte, error) {
		path := filepath.Join(kit, name)
		info, e := os.Lstat(path)
		if e != nil {
			return nil, e
		}
		if !info.Mode().IsRegular() {
			return nil, fmt.Errorf("not a regular file: %s", name)
		}
		b, e := os.ReadFile(path)
		if e != nil {
			return nil, e
		}
		if entries[name] != fmt.Sprintf("%x", sha256.Sum256(b)) {
			return nil, fmt.Errorf("no-BDB profile checksum mismatch: %s", name)
		}
		return b, nil
	}
	b, err := readChecked("sources.json")
	if err != nil {
		return nil, fmt.Errorf("no-BDB profile: %w", err)
	}
	var m struct {
		Profile  string `json:"pythonProfile"`
		Archives map[string]struct {
			Filename string `json:"filename"`
			SHA256   string `json:"sha256"`
		} `json:"pythonProfileArchives"`
	}
	if err = json.Unmarshal(b, &m); err != nil {
		return nil, fmt.Errorf("no-BDB profile metadata invalid: %w", err)
	}
	a, ok := m.Archives[runtime.GOARCH]
	if m.Profile != "no-berkeley-db-v1" || !ok || a.Filename != filename || len(a.SHA256) != 64 || entries[filename] != a.SHA256 {
		return nil, errors.New("no-BDB profile metadata mismatch for current architecture")
	}
	return readChecked(filename)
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
