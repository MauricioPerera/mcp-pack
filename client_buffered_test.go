package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"io"
	"strings"
	"testing"
	"time"
)

// The notification and the response are already in the same read. Cancel
// between tokens to reproduce slow notification handling without a timer race.
func TestBufferedResponse(t *testing.T) {
	const hello = `{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}`
	notice := `{"jsonrpc":"2.0","method":"notifications/message","params":{"data":"` +
		strings.Repeat("a", 1<<20) + `"}}`
	for _, tc := range []struct {
		name, response, want string
	}{
		{"catalog", `{"jsonrpc":"2.0","id":2,"result":{"tools":[]}}`, "[]\n"},
		{"tool", `{"jsonrpc":"2.0","id":2,"result":{"isError":true,"content":[]}}`, `{"isError":true,"content":[]}` + "\n"},
		{"protocol", `{"jsonrpc":"2.0","id":3,"result":{"tools":[]}}`, ""},
		{"cursor", `{"jsonrpc":"2.0","id":2,"result":{"tools":[],"nextCursor":"more"}}`, ""},
	} {
		t.Run(tc.name, func(t *testing.T) {
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			input := hello + "\n" + notice + "\n" + tc.response + "\n"
			lines := bufio.NewScanner(strings.NewReader(input))
			lines.Buffer(make([]byte, len(input)+1), 32<<20)
			tokens := 0
			lines.Split(func(data []byte, eof bool) (int, []byte, error) {
				if tokens == 0 && len(data) != len(input) {
					t.Fatal("fixture did not deliver all lines in one read")
				}
				if tokens == 2 {
					cancel()
				}
				tokens++
				return bufio.ScanLines(data, eof)
			})
			c := client{ctx: ctx, in: io.Discard, lines: lines}
			args := []string{"catalog"}
			if tc.name == "tool" {
				args = []string{"call", "demo"}
			}
			var out bytes.Buffer
			err := c.run(args, &out)
			if tokens != 3 || out.String() != tc.want {
				t.Fatalf("tokens=%d output=%q error=%v", tokens, out.String(), err)
			}
			switch tc.name {
			case "catalog":
				if err != nil {
					t.Fatal(err)
				}
			case "tool":
				if !errors.Is(err, toolError) {
					t.Fatalf("lost tool error: %v", err)
				}
			case "protocol":
				if err == nil || !strings.Contains(err.Error(), "unexpected response ID 3") {
					t.Fatalf("lost protocol error: %v", err)
				}
			case "cursor":
				if !errors.Is(err, context.Canceled) {
					t.Fatalf("sent another request after cancellation: %v", err)
				}
			}
		})
	}
	t.Run("unterminated", func(t *testing.T) {
		// A partial frame must not become a response when the deadline kills the server.
		const server = `read -r init
echo '` + hello + `'
read -r initialized
read -r request
printf '%s' '{"jsonrpc":"2.0","id":2,"result":{"tools":[]}}'
exec sleep 30`
		var out bytes.Buffer
		err := session("sh", []string{"-c", server}, []string{"catalog"}, &out, time.Second, time.Second)
		if !errors.Is(err, context.DeadlineExceeded) || out.Len() != 0 {
			t.Fatalf("incomplete message: %q %v", out.String(), err)
		}
	})
}
