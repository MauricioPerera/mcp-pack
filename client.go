// The Linux runner is shared by all packaged servers.
package main

import (
	"bufio"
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

type object = map[string]any
type raw = json.RawMessage
type client struct {
	in    io.Writer
	lines *bufio.Scanner
	seq   int
}

func (c *client) send(msg object) error {
	msg["jsonrpc"] = "2.0"
	return json.NewEncoder(c.in).Encode(msg)
}
func (c *client) rpc(method string, params object, dest any) error {
	c.seq++
	if err := c.send(object{"id": c.seq, "method": method, "params": params}); err != nil {
		return err
	}
	for c.lines.Scan() {
		var m struct {
			JSONRPC, Method   string
			ID, Result, Error raw
		}
		if err := json.Unmarshal(c.lines.Bytes(), &m); err != nil {
			return fmt.Errorf("stdout must contain JSON-RPC only: %w", err)
		}
		if m.JSONRPC != "2.0" {
			return errors.New("missing JSON-RPC version")
		}
		if m.Method != "" {
			if m.ID == nil {
				continue
			}
			response := object{"id": m.ID}
			if m.Method == "ping" {
				response["result"] = object{}
			} else {
				response["error"] = object{"code": -32601, "message": "Unsupported client method"}
			}
			if err := c.send(response); err != nil {
				return err
			}
			continue
		}
		if string(m.ID) != fmt.Sprint(c.seq) {
			return fmt.Errorf("unexpected response ID %s", m.ID)
		}
		if len(m.Error) > 0 {
			return fmt.Errorf("%s: %s", method, m.Error)
		}
		return json.Unmarshal(m.Result, dest)
	}
	if err := c.lines.Err(); err != nil {
		return err
	}
	return fmt.Errorf("server closed stdout during %s", method)
}
func (c *client) list() ([]object, error) {
	all := []object{}
	args := object{}
	seen := map[string]bool{}
	for {
		var page struct {
			Tools      []object
			NextCursor string
		}
		if err := c.rpc("tools/list", args, &page); err != nil {
			return nil, err
		}
		if page.Tools == nil {
			return nil, errors.New("missing tools array")
		}
		all = append(all, page.Tools...)
		if page.NextCursor == "" {
			return all, nil
		}
		if seen[page.NextCursor] || len(seen) >= 1000 {
			return nil, errors.New("invalid pagination")
		}
		seen[page.NextCursor] = true
		args["cursor"] = page.NextCursor
	}
}

var toolError = errors.New("tool returned isError")

func (c *client) run(args []string) error {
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
	out := json.NewEncoder(os.Stdout)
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
			var status struct{ IsError bool }
			if err := json.Unmarshal(result, &status); err != nil {
				return err
			}
			if err := out.Encode(result); err != nil {
				return err
			}
			if status.IsError {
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
			fmt.Println(t["name"])
		}
	}
	return nil
}
func run(args []string) error {
	if filepath.Base(os.Args[0]) == "mcp-pack-"+runtime.GOARCH {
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
			process := exec.Command(server, config.Args...)
			process.Stdin, process.Stdout, process.Stderr = os.Stdin, os.Stdout, os.Stderr
			return process.Run()
		}
	}
	if args[0] == "serve" {
		return syscall.Exec(server, append([]string{server}, config.Args...), os.Environ())
	}
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	defer cancel()
	cmd := exec.CommandContext(ctx, server, config.Args...)
	cmd.Stderr = os.Stderr
	in, err := cmd.StdinPipe()
	if err != nil {
		return err
	}
	reader, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	if err = cmd.Start(); err != nil {
		return err
	}
	c := client{in: in, lines: bufio.NewScanner(reader)}
	c.lines.Buffer(nil, 32<<20)
	err = c.run(args)
	in.Close()
	reader.Close()
	timer := time.AfterFunc(time.Second, cancel)
	cmd.Wait()
	timer.Stop()
	if ctx.Err() == context.DeadlineExceeded {
		return ctx.Err()
	}
	return err
}
func main() {
	if err := run(os.Args[1:]); err != nil {
		var status *exec.ExitError
		if errors.As(err, &status) {
			os.Exit(status.ExitCode())
		}
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
