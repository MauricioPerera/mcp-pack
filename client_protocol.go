package main

import (
	"encoding/json"
	"errors"
	"strconv"
	"strings"
)

// The frame decoder already checked JSON syntax. Compare a numeric token
// with the positive request sequence without a float or a power of ten.
func matchesResponseID(id raw, seq int) bool {
	if len(id) == 0 || id[0] < '0' || id[0] > '9' {
		return false
	}
	want, number := strconv.Itoa(seq), string(id)
	if number == want {
		return true
	}
	exponent := 0
	if i := strings.IndexAny(number, "eE"); i >= 0 {
		value, err := strconv.Atoi(number[i+1:])
		if err != nil {
			return false
		}
		exponent, number = value, number[:i]
	}
	whole, fraction, _ := strings.Cut(number, ".")
	digits := strings.TrimLeft(whole+fraction, "0")
	// 1200.00e-1 and 120 have the same significant digits and decimal point.
	return exponent == len(want)-len(digits)+len(fraction) &&
		strings.TrimRight(digits, "0") == strings.TrimRight(want, "0")
}

// Decode only the exact MCP status key. Keep extension fields and the
// original, possibly high-precision payload untouched for the caller.
func toolFailed(result raw) (bool, error) {
	var fields map[string]raw
	if err := json.Unmarshal(result, &fields); err != nil {
		return false, err
	}
	if fields == nil {
		return false, errors.New("expected a tool result object")
	}
	switch string(fields["isError"]) {
	case "", "false":
		return false, nil
	case "true":
		return true, nil
	default:
		return false, errors.New("expected boolean isError")
	}
}
