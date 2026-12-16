// A small AES-GCM bridge for the bundled Python runtime. Key and data use
// pipes only. It has no knowledge of packages, filenames or user accounts.
package main

import (
	"crypto/aes"
	"crypto/cipher"
	"crypto/rand"
	"errors"
	"io"
	"os"
)

const maxPlain = 2 << 20

var invalid = errors.New("invalid protected input")

func process(mode string, reader io.Reader) ([]byte, error) {
	key := make([]byte, 32)
	if _, err := io.ReadFull(reader, key); err != nil {
		return nil, invalid
	}
	var size [1]byte
	if _, err := io.ReadFull(reader, size[:]); err != nil || size[0] == 0 {
		return nil, invalid
	}
	header := make([]byte, size[0])
	if _, err := io.ReadFull(reader, header); err != nil {
		return nil, invalid
	}
	block, err := aes.NewCipher(key)
	if err != nil {
		return nil, invalid
	}
	aead, err := cipher.NewGCM(block)
	if err != nil {
		return nil, invalid
	}
	n := aead.NonceSize()
	overhead := n + aead.Overhead()
	body, err := io.ReadAll(io.LimitReader(reader, int64(maxPlain+overhead+1)))
	if err != nil {
		return nil, invalid
	}
	switch mode {
	case "seal":
		if len(body) == 0 || len(body) > maxPlain {
			return nil, invalid
		}
		iv := make([]byte, n)
		if _, err := rand.Read(iv); err != nil {
			return nil, invalid
		}
		return aead.Seal(iv, iv, body, header), nil
	case "open":
		if len(body) <= overhead || len(body) > maxPlain+overhead {
			return nil, invalid
		}
		return aead.Open(nil, body[:n], body[n:], header)
	default:
		return nil, invalid
	}
}

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	data, err := process(os.Args[1], os.Stdin)
	if err != nil {
		os.Exit(1)
	}
	if n, err := os.Stdout.Write(data); err != nil || n != len(data) {
		os.Exit(1)
	}
}
