package main

import (
	"bytes"
	"context"
	"errors"
	"os/exec"
	"strings"
	"syscall"
	"testing"
	"time"
)

// The overall timeout expires before the shutdown grace. A descendant can
// still own either pipe after the server has answered and stopped on EOF.
const deadlineServer = `
read -r init
echo '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}'
read -r initialized
read -r request
if [ "$1" = missing ]; then sleep 3 & exit 17; fi
echo '{"jsonrpc":"2.0","id":2,"result":{"tools":[]}}'
while read -r line; do :; done
case "$1" in
  nonzero) sleep 3 & exit 17 ;;
  success) sleep 3 2>/dev/null & exit 0 ;;
  signal) sleep 3 >/dev/null & kill -TERM "$$" ;;
  active) exec sleep 30 ;;
esac
`

func TestSessionDeadline(t *testing.T) {
	for _, mode := range []string{"nonzero", "success", "signal", "active", "missing"} {
		t.Run(mode, func(t *testing.T) {
			var output bytes.Buffer
			start := time.Now()
			err := session("sh", []string{"-c", deadlineServer, "fixture", mode},
				[]string{"test"}, &output, 750*time.Millisecond, 4*time.Second)
			if time.Since(start) >= 3*time.Second {
				t.Fatal("deadline did not bound waiting for inherited writers")
			}
			if mode != "success" && output.Len() != 0 {
				t.Fatalf("unexpected stdout: %q", output.String())
			}
			var exit *exec.ExitError
			switch mode {
			case "nonzero":
				if !errors.As(err, &exit) || exit.ExitCode() != 17 {
					t.Fatalf("lost exit 17: %v", err)
				}
			case "success":
				if err != nil || !strings.Contains(output.String(), `"ok":true`) {
					t.Fatalf("lost successful response: %q, %v", output.String(), err)
				}
			case "signal":
				if !errors.As(err, &exit) || exit.Sys().(syscall.WaitStatus).Signal() != syscall.SIGTERM {
					t.Fatalf("lost SIGTERM: %v", err)
				}
			case "active", "missing":
				if !errors.Is(err, context.DeadlineExceeded) {
					t.Fatalf("expected a real deadline error: %v", err)
				}
			}
		})
	}
}
