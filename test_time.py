"""Integration test for the pinned mcp-time release, without external Python modules."""
import argparse
import json
from pathlib import Path
import subprocess

from pack import probe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Path to the built mcp-time package")
    root = parser.parse_args().bundle.resolve()
    expected = {"current_time", "convert_timezone", "compare_time", "relative_time", "add_time"}
    assert set(probe(root, "list").splitlines()) == expected
    assert "convert_timezone" in probe(root, "search", "timezone").splitlines()
    desc = json.loads(probe(root, "describe", "convert_timezone"))
    assert "output_timezone" in desc["inputSchema"]["properties"]

    def check(cmd, data, expected_text):
        result = json.loads(probe(root, *cmd, json.dumps(data, separators=(",", ":"))))
        assert not result.get("isError"), result
        print(result)
        assert expected_text in result["content"][0]["text"], result

    check(["call", "convert_timezone"], {
        "time": "2026-01-15T12:00:00Z", "input_timezone": "UTC",
        "output_timezone": "Asia/Tokyo", "format": "2006-01-02 15:04:05 -07:00"
    }, "2026-01-15 21:00:00 +09:00")
    check(["call", "add_time"], {
        "time": "2026-01-15T23:45:00Z", "duration": "45m", "timezone": "UTC",
        "format": "2006-01-02 15:04:05"
    }, "2026-01-16 00:30:00")
    for cmd in [("call", "add_time", "[]"), ("describe", "unknown"), ("call", "add_time", "{}")]:
        try:
            probe(root, *cmd)
        except subprocess.CalledProcessError:
            continue
        raise AssertionError(f"Expected failure for {cmd}")
    print("OK: discovery, time conversion, rollover and three negative cases")


if __name__ == "__main__":
    main()
