package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"strconv"
	"strings"
	"testing"
	"time"
)

// Send the body early and release the complete line just before the deadline.
// Only the final newline, not the JSON decoding and re-encoding, is on the wire.
func responseServer(mode string) {
	reader := bufio.NewScanner(os.Stdin)
	reader.Scan()
	fmt.Println(`{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}`)
	reader.Scan()
	reader.Scan()
	if mode == "next" {
		fmt.Println(`{"jsonrpc":"2.0","id":2,"result":{"tools":[],"nextCursor":"more"}}`)
		reader.Scan()
		time.Sleep(30 * time.Second)
		return
	}
	fmt.Print(`{"jsonrpc":"2.0","id":2,"result":`)
	if mode == "tool" {
		fmt.Print(`{"isError":true,"content":[{"type":"text","text":"`)
	} else {
		fmt.Print(`{"tools":[{"name":"demo","inputSchema":{},"description":"`)
	}
	block := strings.Repeat(`\u0061`, 1<<10)
	for i := 0; i < 3072; i++ {
		fmt.Print(block)
	}
	fmt.Print(`"}]}}`)
	at, _ := strconv.ParseInt(os.Getenv("MCP_PACK_RELEASE_NS"), 10, 64)
	time.Sleep(time.Until(time.Unix(0, at)))
	fmt.Println()
	if mode == "nonzero" {
		os.Exit(17)
	}
	os.Exit(0)
}

func TestSessionResponse(t *testing.T) {
	if mode := os.Getenv("MCP_PACK_RESPONSE_FIXTURE"); mode != "" {
		responseServer(mode)
		return
	}
	exe, err := os.Executable()
	if err != nil {
		t.Fatal(err)
	}
	for _, mode := range []string{"nonzero", "tool", "success", "next"} {
		t.Run(mode, func(t *testing.T) {
			args := []string{"catalog"}
			if mode == "tool" {
				args = []string{"call", "demo"}
			}
			var out bytes.Buffer
			const limit = 3 * time.Second
			t.Setenv("MCP_PACK_RESPONSE_FIXTURE", mode)
			release := time.Now().Add(limit - 150*time.Millisecond)
			t.Setenv("MCP_PACK_RELEASE_NS", strconv.FormatInt(release.UnixNano(), 10))
			err := session(exe, []string{"-test.run=^TestSessionResponse$"}, args, &out, limit, time.Second)
			var status *exec.ExitError
			switch mode {
			case "nonzero":
				if !errors.As(err, &status) || status.ExitCode() != 17 || out.Len() != 0 {
					t.Fatalf("expected exit 17 and no output, got %v, %d bytes", err, out.Len())
				}
			case "tool":
				if !errors.Is(err, toolError) || out.Len() < 3<<20 || !bytes.Contains(out.Bytes(), []byte(`"isError":true`)) {
					t.Fatalf("lost tool error: %v, %d bytes", err, out.Len())
				}
			case "success":
				if err != nil || out.Len() < 3<<20 || !bytes.Contains(out.Bytes(), []byte(`"name":"demo"`)) {
					t.Fatalf("lost catalog: %v, %d bytes", err, out.Len())
				}
			case "next":
				if !errors.Is(err, context.DeadlineExceeded) || out.Len() != 0 {
					t.Fatalf("expected timeout on second page, got %v, %d bytes", err, out.Len())
				}
			}
		})
	}
}
