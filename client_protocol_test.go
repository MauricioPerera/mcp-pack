package main

import (
	"bufio"
	"bytes"
	"context"
	"errors"
	"fmt"
	"io"
	"strings"
	"testing"
	"time"
)

// Exercise the same RPC pump as the command, including the server exit path.
func TestClientProtocol(t *testing.T) {
	t.Run("tool status", func(t *testing.T) {
		const server = `read -r init
echo '{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}'
read -r initialized
read -r request
printf '{"jsonrpc":"2.0","id":2,"result":%s}\n' "$1"
exit "$2"`
		for _, tc := range []struct {
			fields string
			exit   string
			failed bool
		}{
			{`"isError":true,"IsError":false`, "0", true},
			{`"IsError":false,"isError":true`, "0", true},
			{`"isError":true,"IsError":false`, "17", true},
			{`"isError":true`, "17", true},
			{`"isError":false,"IsError":true`, "0", false},
			{`"ISERROR":true`, "0", false},
			{`"IsError":{"custom":true},"extra":9007199254740993`, "0", false},
			{`"is\u0045rror":true,"extra":"ok"`, "0", true},
		} {
			body := `{"content":[{"type":"text","text":"stored"}],` + tc.fields + "}"
			var output bytes.Buffer
			err := session("sh", []string{"-c", server, "fixture", body, tc.exit},
				[]string{"call", "demo"}, &output, 5*time.Second, time.Second)
			if (err != nil) != tc.failed || errors.Is(err, toolError) != tc.failed || output.String() != body+"\n" {
				t.Errorf("%s exit %s: unexpected result %q, error %v", tc.fields, tc.exit, output.String(), err)
			}
		}
	})
	t.Run("status type", func(t *testing.T) {
		for _, flag := range []string{`"false"`, "1", "null", "[]", "{}"} {
			hello := `{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2025-11-25","capabilities":{"tools":{}}}}`
			frame := `{"jsonrpc":"2.0","id":2,"result":{"content":[],"isError":` + flag + "}}"
			lines := bufio.NewScanner(strings.NewReader(hello + "\n" + frame + "\n"))
			c := client{ctx: context.Background(), in: io.Discard, lines: lines}
			var output bytes.Buffer
			if err := c.run([]string{"call", "demo"}, &output); err == nil || output.Len() > 0 {
				t.Errorf("invalid flag %s produced %q, %v", flag, output.String(), err)
			}
		}
	})
	t.Run("exact response ID", func(t *testing.T) {
		for _, tc := range []struct {
			seq int
			id  string
			ok  bool
		}{
			{1, "1", true}, {1, "1.0", true}, {1, "0.0100E+02", true},
			{1, "100e-2", true}, {10, "1e1", true}, {120, "1200.00e-1", true},
			{10, "1", false}, {1, "10", false}, {1, "1.0000000000000000001", false},
			{1, "0.99999999999999999999", false}, {1, "1e999999999999999999999", false},
			{1, "1.1", false}, {1, "-1", false}, {1, "true", false}, {1, "null", false},
			{1, `"1"`, false}, {1, "0e100", false}, {1, "2", false},
			{1, `1,"ID":2`, true}, {1, `2,"ID":1`, false},
		} {
			frame := fmt.Sprintf(`{"jsonrpc":"2.0","id":%s,"result":{"tools":[]}}`, tc.id)
			c := client{ctx: context.Background(), seq: tc.seq - 1, in: io.Discard,
				lines: bufio.NewScanner(strings.NewReader(frame + "\n"))}
			var result object
			err := c.rpc("tools/list", object{}, &result)
			if (err == nil) != tc.ok || (result != nil) != tc.ok {
				t.Errorf("sent %d, received %s: got %v, %v", tc.seq, tc.id, result, err)
			}
		}
	})
}
