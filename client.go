// The Linux runner is shared by all packaged servers.
package main

import (
	"bufio"
	"bytes"
	"cmp"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"syscall"
	"time"
)

// Set only on immutable profile-specific bootstrapper builds.
var builderRuntimeProfile string

type object = map[string]any
type raw = json.RawMessage
type client struct {
	ctx   context.Context
	in    io.Writer
	lines *bufio.Scanner
	seq   int
}

func (c *client) send(msg object) error {
	if err := c.ctx.Err(); err != nil {
		return err
	}
	msg["jsonrpc"] = "2.0"
	err := json.NewEncoder(c.in).Encode(msg)
	return cmp.Or(c.ctx.Err(), err)
}
func (c *client) rpc(method string, params object, dest any) error {
	c.seq++
	if err := c.send(object{"id": c.seq, "method": method, "params": params}); err != nil {
		return err
	}
	for c.lines.Scan() {
		// ScanLines can return an unterminated fragment after a failed read.
		if err := c.lines.Err(); err != nil {
			return err
		}
		// Match protocol keys exactly. Struct decoding folds ID into id.
		var fields map[string]raw
		if err := json.Unmarshal(c.lines.Bytes(), &fields); err != nil {
			return fmt.Errorf("stdout must contain JSON-RPC only: %w", err)
		}
		var version, request string
		if json.Unmarshal(fields["jsonrpc"], &version) != nil || version != "2.0" {
			return errors.New("missing JSON-RPC version")
		}
		id := fields["id"]
		if name, ok := fields["method"]; ok {
			if json.Unmarshal(name, &request) != nil || request == "" {
				return errors.New("invalid JSON-RPC method")
			}
			if id == nil {
				continue
			}
			response := object{"id": id}
			if request == "ping" {
				response["result"] = object{}
			} else {
				response["error"] = object{"code": -32601, "message": "Unsupported client method"}
			}
			if err := c.send(response); err != nil {
				return err
			}
			continue
		}
		if !matchesResponseID(id, c.seq) {
			return fmt.Errorf("unexpected response ID %s", id)
		}
		if failure := fields["error"]; failure != nil {
			return fmt.Errorf("%s: %s", method, failure)
		}
		// Tool schemas can contain integer constraints beyond float64 precision.
		decoder := json.NewDecoder(bytes.NewReader(fields["result"]))
		decoder.UseNumber()
		return decoder.Decode(dest)
	}
	return cmp.Or(c.ctx.Err(), c.lines.Err(), fmt.Errorf("server closed stdout during %s", method))
}
func (c *client) list() ([]object, error) {
	all := []object{}
	args := object{}
	seen := map[string]bool{}
	for pages := 0; pages < 1000; pages++ {
		// Struct decoding folds key case and accepts null for string fields.
		// Inspect each page before flattening it into the CLI catalog.
		var page object
		if err := c.rpc("tools/list", args, &page); err != nil {
			return nil, err
		}
		tools, ok := page["tools"].([]any)
		if !ok {
			return nil, errors.New("missing tools array")
		}
		value, present := page["nextCursor"]
		cursor, isString := value.(string)
		if present && !isString {
			return nil, errors.New("invalid tools/list cursor")
		}
		if seen[cursor] {
			return nil, errors.New("invalid pagination")
		}
		for _, item := range tools {
			tool, ok := item.(object)
			if !ok {
				return nil, errors.New("invalid tool definition")
			}
			all = append(all, tool)
		}
		if cursor == "" {
			return all, nil
		}
		seen[cursor] = true
		args["cursor"] = cursor
	}
	return nil, errors.New("too many catalog pages")
}

var toolError = errors.New("tool returned isError")

func (c *client) run(args []string, output io.Writer) error {
	var init struct {
		ProtocolVersion string
		ServerInfo      object
		Capabilities    map[string]raw
	}
	if err := c.rpc("initialize", object{"protocolVersion": "2025-11-25", "clientInfo": object{"name": "mcp-pack", "version": "0.4.0"}, "capabilities": object{}}, &init); err != nil {
		return err
	}
	switch init.ProtocolVersion {
	case "2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05":
	default:
		return fmt.Errorf("unsupported protocol %q", init.ProtocolVersion)
	}
	if init.Capabilities["tools"] == nil {
		return errors.New("server has no tools capability")
	}
	if err := c.send(object{"method": "notifications/initialized"}); err != nil {
		return err
	}
	out := json.NewEncoder(output)
	out.SetEscapeHTML(false)
	if args[0] == "call" {
		data := []byte("{}")
		if len(args) == 3 {
			if args[2] == "--help" {
				args = []string{"describe", args[1]}
			} else if args[2] == "-" {
				b, err := io.ReadAll(io.LimitReader(os.Stdin, 16<<20+1))
				if err != nil {
					return err
				}
				if len(b) > 16<<20 {
					return errors.New("input too large")
				}
				data = b
			} else {
				data = []byte(args[2])
			}
		}
		if args[0] == "call" {
			var input map[string]raw
			if json.Unmarshal(data, &input) != nil || input == nil {
				return errors.New("expected JSON object")
			}
			var result raw
			if err := c.rpc("tools/call", object{"name": args[1], "arguments": input}, &result); err != nil {
				return err
			}
			failed, err := toolFailed(result)
			if err != nil {
				return err
			}
			if err := out.Encode(result); err != nil {
				return err
			}
			if failed {
				return toolError
			}
			return nil
		}
	}
	tools, err := c.list()
	if err != nil {
		return err
	}
	switch args[0] {
	case "catalog":
		return out.Encode(tools)
	case "test":
		return out.Encode(object{"protocol": init.ProtocolVersion, "server": init.ServerInfo, "tools": len(tools), "ok": true})
	case "describe":
		for _, t := range tools {
			if t["name"] == args[1] {
				return out.Encode(t)
			}
		}
		return fmt.Errorf("unknown tool %q", args[1])
	default:
		for _, t := range tools {
			if args[0] == "search" && !strings.Contains(strings.ToLower(fmt.Sprint(t["name"], " ", t["description"])), strings.ToLower(args[1])) {
				continue
			}
			if _, err := fmt.Fprintln(output, t["name"]); err != nil {
				return err
			}
		}
	}
	return nil
}
func run(args []string) error {
	base := filepath.Base(os.Args[0])
	if builderRuntimeProfile != "" {
		if builderRuntimeProfile != "no-berkeley-db-v1" && builderRuntimeProfile != "no-berkeley-db-v2" {
			return fmt.Errorf("unsupported bootstrap profile %q", builderRuntimeProfile)
		}
		return builder(args)
	}
	if base == "mcp-pack-"+runtime.GOARCH || base == "mcp-pack-bootstrap-v1-"+runtime.GOARCH || base == "mcp-pack-bootstrap-v2-"+runtime.GOARCH || base == "mcp-pack-bootstrap-v2-r19-"+runtime.GOARCH {
		if strings.HasPrefix(base, "mcp-pack-bootstrap-") {
			return errors.New("profile bootstrapper requires an explicit build profile")
		}
		return builder(args)
	}
	usage := "mcp test | accept | list | catalog | search TEXT | describe TOOL | call TOOL [JSON|-] | serve"
	if len(args) == 0 || args[0] == "--help" {
		fmt.Println(usage)
		return nil
	}
	switch args[0] {
	case "call":
		if len(args) < 2 || len(args) > 3 {
			return errors.New(usage)
		}
	case "describe", "search":
		if len(args) != 2 {
			return errors.New(usage)
		}
	case "serve", "accept", "list", "test", "catalog":
		if len(args) != 1 {
			return errors.New(usage)
		}
	default:
		return errors.New(usage)
	}
	exe, err := os.Executable()
	if err != nil {
		return err
	}
	root := filepath.Dir(filepath.Dir(exe))
	manifest, err := os.ReadFile(filepath.Join(root, "manifest.json"))
	if err != nil {
		return err
	}
	var config struct {
		Args                            []string
		Adapter, Script, ContractSHA256 string
	}
	if err := json.Unmarshal(manifest, &config); err != nil {
		return err
	}
	contract := config.ContractSHA256 != ""
	if contract && (config.Adapter != "python" || config.Script != "server.py" || len(config.Args) != 0) {
		return errors.New("invalid contract manifest")
	}
	if args[0] == "accept" && !contract {
		return errors.New("this bundle does not include declarative tests")
	}
	server := filepath.Join(root, "bin", "server-"+runtime.GOARCH)
	if config.Adapter != "" {
		if !filepath.IsLocal(config.Script) {
			return errors.New("invalid script path")
		}
		dir, err := os.MkdirTemp("", "mcp-pack-*")
		if err != nil {
			return err
		}
		defer os.RemoveAll(dir)
		if err = unpack(filepath.Join(root, "bin", "runtime-"+runtime.GOARCH+".tar.gz"), dir); err != nil {
			return err
		}
		script := filepath.Join(dir, config.Script)
		switch config.Adapter {
		case "python":
			server = filepath.Join(dir, "python", "bin", "python3.12")
			if contract {
				entry := "server.py"
				if args[0] == "accept" {
					entry = "accept.py"
				}
				config.Args = []string{"-I", "-B", "-S", filepath.Join(root, "bin", entry)}
			} else {
				config.Args = append([]string{"-I", "-B", script}, config.Args...)
			}
		case "node":
			server = filepath.Join(dir, "node")
			config.Args = append([]string{script}, config.Args...)
		default:
			return errors.New("unknown runtime")
		}
		if args[0] == "serve" || args[0] == "accept" {
			return runAttached(exec.Command(server, config.Args...))
		}
	}
	if args[0] == "serve" {
		return syscall.Exec(server, append([]string{server}, config.Args...), os.Environ())
	}
	return session(server, config.Args, args, os.Stdout, 60*time.Second, time.Second)
}

// Diagnostic delivery is best effort. A pipe with no reader must not replace
// the server's exit status, and a full one must not stall the session.
type diagnosticWriter struct{}

func (diagnosticWriter) Write(p []byte) (int, error) {
	// A blocked write may outlive this call. Own the bytes until it returns.
	data := bytes.Clone(p)
	done := make(chan error, 1)
	go func() {
		for len(data) > 0 {
			// Unlike os.Stderr.Write, return EPIPE without raising SIGPIPE.
			n, err := syscall.Write(2, data)
			if err == syscall.EINTR {
				continue
			}
			if err != nil {
				done <- err
				return
			}
			data = data[n:]
		}
		done <- nil
	}()
	timer := time.NewTimer(200 * time.Millisecond)
	defer timer.Stop()
	select {
	case err := <-done:
		if err != nil {
			return 0, err
		}
		return len(p), nil
	case <-timer.C:
		return 0, os.ErrDeadlineExceeded
	}
}

func session(server string, serverArgs, args []string, output io.Writer, timeout, grace time.Duration) error {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	cmd := exec.CommandContext(ctx, server, serverArgs...)
	// Own the pipes so Wait can reap the server while descendants still write.
	reader, stdout, err := os.Pipe()
	if err != nil {
		return err
	}
	defer reader.Close()
	defer stdout.Close()
	diagnostics, stderr, err := os.Pipe()
	if err != nil {
		return err
	}
	defer diagnostics.Close()
	defer stderr.Close()
	cmd.Stdout, cmd.Stderr = stdout, stderr
	killed := false
	cmd.Cancel = func() error {
		err := cmd.Process.Kill()
		killed = err == nil
		return err
	}
	in, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	if err = cmd.Start(); err != nil {
		return err
	}
	stdout.Close()
	stderr.Close()
	// Wait independently of RPC reads: descendants can keep both pipes open
	// even if the server exits before replying. Wait also joins cmd.Cancel.
	exited := make(chan struct{})
	var waitErr error
	go func() {
		waitErr = cmd.Wait()
		close(exited)
	}()
	// Never close a live server's read ends on cancellation. Otherwise our
	// SIGPIPE can race the intended kill and obscure the shutdown reason.
	stopRead := context.AfterFunc(ctx, func() {
		<-exited
		reader.Close()
		diagnostics.Close()
	})
	defer stopRead()
	relayed := make(chan struct{})
	go func() {
		defer close(relayed)
		if _, err := io.Copy(diagnosticWriter{}, diagnostics); err != nil {
			// Stop forwarding after the first failure but keep the server writable.
			_, _ = io.Copy(io.Discard, diagnostics)
		}
	}()
	c := client{ctx: ctx, in: in, lines: responseScanner(ctx, reader)}
	// A valid RPC response alone does not establish a successful CLI invocation.
	var pending bytes.Buffer
	err = c.run(args, &pending)
	in.Close()
	timer := time.AfterFunc(grace, cancel)
	_, drainErr := io.Copy(io.Discard, reader)
	<-relayed
	<-exited
	timer.Stop()
	if err != nil {
		if errors.Is(err, toolError) {
			_, _ = pending.WriteTo(output)
		}
		return err
	}
	// Cancellation may have stopped only the drain of inherited pipes.
	if waitErr != nil {
		var exit *exec.ExitError
		if killed && errors.As(waitErr, &exit) && exit.Sys().(syscall.WaitStatus).Signal() == syscall.SIGKILL {
			if ctx.Err() == context.DeadlineExceeded {
				return ctx.Err()
			}
			return errors.New("server did not stop after stdin closed")
		}
		if !errors.Is(waitErr, ctx.Err()) || !cmd.ProcessState.Success() {
			return waitErr
		}
	}
	if drainErr != nil && !errors.Is(drainErr, os.ErrClosed) {
		return drainErr
	}
	_, err = pending.WriteTo(output)
	return err
}
func main() {
	if err := run(os.Args[1:]); err != nil {
		if status, ok := err.(attachedExit); ok {
			os.Exit(status.ExitCode())
		}
		fmt.Fprintln(diagnosticWriter{}, err)
		if status, ok := err.(*exec.ExitError); ok && status.ExitCode() > 0 {
			os.Exit(status.ExitCode())
		}
		os.Exit(1)
	}
}
