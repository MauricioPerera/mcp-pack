package main

import (
	"bufio"
	"context"
	"io"
)

// A single pipe read can deliver a notification and the final response.
// Enforce the deadline on reads, not on messages already in the scanner.
type responseReader struct {
	ctx context.Context
	src io.Reader
}

func responseScanner(ctx context.Context, src io.Reader) *bufio.Scanner {
	lines := bufio.NewScanner(responseReader{ctx: ctx, src: src})
	lines.Buffer(nil, 32<<20)
	return lines
}

func (r responseReader) Read(p []byte) (int, error) {
	if err := r.ctx.Err(); err != nil {
		return 0, err
	}
	n, err := r.src.Read(p)
	if expired := r.ctx.Err(); expired != nil {
		return 0, expired
	}
	return n, err
}
