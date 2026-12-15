package main

import (
	"archive/tar"
	"compress/gzip"
	"os"
	"path/filepath"
	"testing"
)

func fixture(t *testing.T, name string, kind byte) string {
	t.Helper()
	path := filepath.Join(t.TempDir(), "bundle.tgz")
	f, err := os.Create(path)
	if err != nil {
		t.Fatal(err)
	}
	gz := gzip.NewWriter(f)
	tw := tar.NewWriter(gz)
	h := &tar.Header{Name: name, Mode: 0755, Typeflag: kind}
	if kind == tar.TypeReg {
		h.Size = 2
	} else {
		h.Linkname = "other"
	}
	if err := tw.WriteHeader(h); err != nil {
		t.Fatal(err)
	}
	if h.Size > 0 {
		if _, err := tw.Write([]byte("ok")); err != nil {
			t.Fatal(err)
		}
	}
	for _, e := range []error{tw.Close(), gz.Close(), f.Close()} {
		if e != nil {
			t.Fatal(e)
		}
	}
	return path
}

func TestUnpackRuntime(t *testing.T) {
	dir := t.TempDir()
	filename := "python/bin/python3.12"
	if err := unpack(fixture(t, filename, tar.TypeReg), dir); err != nil {
		t.Fatal(err)
	}
	target := filepath.Join(dir, filename)
	data, err := os.ReadFile(target)
	if err != nil || string(data) != "ok" {
		t.Fatalf("content %q: %v", data, err)
	}
	st, err := os.Stat(target)
	if err != nil || st.Mode().Perm() != 0700 {
		t.Fatalf("expected owner executable: %v %v", st, err)
	}
}
func TestInvalidArchiveMembers(t *testing.T) {
	for _, tt := range []struct {
		name string
		kind byte
	}{
		{"../outside", tar.TypeReg}, {"entry", tar.TypeSymlink}, {"hardlink", tar.TypeLink},
	} {
		if err := unpack(fixture(t, tt.name, tt.kind), t.TempDir()); err == nil {
			t.Errorf("unexpected success for %s", tt.name)
		}
	}
}
