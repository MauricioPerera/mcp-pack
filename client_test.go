package main

import (
	"bytes"
	"context"
	"errors"
	"os/exec"
	"strings"
	"testing"
	"time"
)

// This server waits for EOF before deciding how to terminate, except when
// simulating a stalled RPC. Only "inherited" leaves a writer open on exit.
const fixtureServer = `
if [ "$1" = stalled ]; then exec sleep 30; fi
read -r init
echo '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}'
read -r initialized
read -r request
case "$1" in
  protocol) echo 'invalid json' ;;
  tool) echo '{"jsonrpc":"2.0","id":2,"result":{"isError":true,"content":[]}}' ;;
  *) echo '{"jsonrpc":"2.0","id":2,"result":{"tools":[]}}' ;;
esac
while read -r line; do :; done
case "$1" in
  ok) exit 0 ;;
  late|late-error)
    sleep 0.02
    echo '{"jsonrpc":"2.0","method":"notifications/message","params":{"level":"info","data":"bye"}}' || exit 42
    if [ "$1" = late-error ]; then exit 17; fi
    exit 0 ;;
  flood)
    exec awk 'BEGIN {for (i=0; i<8192; i++) print "{\"jsonrpc\":\"2.0\",\"method\":\"notifications/message\",\"params\":{\"level\":\"info\",\"data\":\"bye\"}}"}' ;;
  inherited) sleep 2 & exit 0 ;;
  hang) exec sleep 30 ;;
  *) exit 17 ;;
esac
`

func TestSessionShutdown(t *testing.T) {
	for _, mode := range []string{"ok", "exit", "protocol", "tool", "hang", "stalled", "late", "late-error", "flood", "inherited"} {
		t.Run(mode, func(t *testing.T) {
			var output bytes.Buffer
			timeout := 5 * time.Second
			if mode == "stalled" {
				timeout = 250 * time.Millisecond
			}
			args := []string{"test"}
			if mode == "tool" {
				args = []string{"call", "demo"}
			}
			started := time.Now()
			err := session("sh", []string{"-c", fixtureServer, "fixture", mode},
				args, &output, timeout, 500*time.Millisecond)
			if mode == "inherited" && time.Since(started) >= 2*time.Second {
				t.Fatal("inherited stdout blocked shutdown")
			}
			success := mode == "ok" || mode == "late" || mode == "flood" || mode == "inherited"
			if !success && mode != "tool" && output.Len() != 0 {
				t.Fatalf("unexpected stdout: %q", output.String())
			}
			switch mode {
			case "ok", "late", "flood", "inherited":
				if err != nil || !strings.Contains(output.String(), `"ok":true`) || strings.Contains(output.String(), "notifications/") {
					t.Fatalf("expected success, got %q, %v", output.String(), err)
				}
			case "exit", "late-error":
				var status *exec.ExitError
				if !errors.As(err, &status) || status.ExitCode() != 17 {
					t.Fatalf("expected exit 17, got %v", err)
				}
			case "protocol":
				if err == nil || !strings.Contains(err.Error(), "stdout must contain JSON-RPC") {
					t.Fatalf("protocol failure masked by exit: %v", err)
				}
			case "tool":
				if !errors.Is(err, toolError) || !strings.Contains(output.String(), `"isError":true`) {
					t.Fatalf("tool error lost: %q, %v", output.String(), err)
				}
			case "hang":
				if err == nil || !strings.Contains(err.Error(), "after stdin closed") {
					t.Fatalf("expected shutdown timeout, got %v", err)
				}
			case "stalled":
				if !errors.Is(err, context.DeadlineExceeded) {
					t.Fatalf("expected overall timeout, got %v", err)
				}
			}
		})
	}
}
