package main

import (
	"crypto/sha256"
	"fmt"
	"os"
	"path/filepath"
	"runtime"
	"testing"
)

func TestNoBDBProfileSelectionAndTamper(t *testing.T) {
	d := t.TempDir()
	arch := runtime.GOARCH
	name := "runtime-no-bdb-v1-" + arch + ".tar.gz"
	archive := []byte("synthetic runtime archive")
	if err := os.WriteFile(filepath.Join(d, name), archive, 0600); err != nil {
		t.Fatal(err)
	}
	h := sha256.Sum256(archive)
	meta := fmt.Sprintf("{\"pythonProfile\":\"no-berkeley-db-v1\",\"pythonProfileArchives\":{\"%s\":{\"filename\":\"%s\",\"sha256\":\"%x\"}}}", arch, name, h)
	if err := os.WriteFile(filepath.Join(d, "sources.json"), []byte(meta), 0600); err != nil {
		t.Fatal(err)
	}
	m := sha256.Sum256([]byte(meta))
	sums := fmt.Sprintf("%x  sources.json\n%x  %s\n", m, h, name)
	if err := os.WriteFile(filepath.Join(d, "SHA256SUMS"), []byte(sums), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := loadNoBDBProfile(d, name); err != nil {
		t.Fatalf("profile not selected: %v", err)
	}
	if err := os.WriteFile(filepath.Join(d, name), []byte("corrupt"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := loadNoBDBProfile(d, name); err == nil {
		t.Fatal("tampered profile accepted")
	}
	if _, err := loadNoBDBProfile(d, "runtime-no-bdb-v1-other.tar.gz"); err == nil {
		t.Fatal("wrong architecture filename accepted")
	}
	if err := os.WriteFile(filepath.Join(d, name), archive, 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(d, "SHA256SUMS"), []byte(sums+sums), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := loadNoBDBProfile(d, name); err == nil {
		t.Fatal("duplicate checksum accepted")
	}
	if err := os.WriteFile(filepath.Join(d, "SHA256SUMS"), []byte(sums), 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(d, "sources.json"), []byte(meta+" "), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := loadNoBDBProfile(d, name); err == nil {
		t.Fatal("tampered metadata accepted")
	}
	if err := os.WriteFile(filepath.Join(d, "sources.json"), []byte(meta), 0600); err != nil {
		t.Fatal(err)
	}
	if err := os.Remove(filepath.Join(d, name)); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(d, "runtime-"+arch+".tar.gz"), archive, 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := loadNoBDBProfile(d, name); err == nil {
		t.Fatal("missing profile accepted in presence of legacy runtime")
	}
}
