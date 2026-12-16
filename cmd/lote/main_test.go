package main

import (
	"bytes"
	"testing"
)

func TestBoundHeaderAndSingleBitChanges(t *testing.T) {
	prefix := append(make([]byte, 32), 3, 'a', 'b', 'c')
	body := []byte("A private example")
	encoded, err := process("seal", ioFor(prefix, body))
	if err != nil {
		t.Fatal(err)
	}
	decoded, err := process("open", ioFor(prefix, encoded))
	if err != nil || !bytes.Equal(body, decoded) {
		t.Fatal("round trip")
	}
	packet := append(prefix, encoded...)
	for i := range packet {
		packet[i] ^= 1
		if output, err := process("open", bytes.NewReader(packet)); err == nil || len(output) != 0 {
			t.Fatalf("accepted tampering at %d", i)
		}
		packet[i] ^= 1
		if output, err := process("open", bytes.NewReader(packet[:i])); err == nil || len(output) != 0 {
			t.Fatalf("accepted truncation at %d", i)
		}
	}
}

func ioFor(header, message []byte) *bytes.Reader {
	return bytes.NewReader(append(bytes.Clone(header), message...))
}
