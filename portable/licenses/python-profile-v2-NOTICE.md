# MCP Pack Python runtime v2 modification notice

CPython 3.12.13 is distributed under the Python Software Foundation terms retained with the runtime. MCP Pack modifies only lib/python3.12/dbm/__init__.py relative to the pinned no-BDB v1 runtime: reject an existing .db or .pag sibling before generic dbm.open selects an unavailable NDBM backend, and avoid reporting the marker as an absent database. The change does not migrate or inspect stored values. Direct dbm.dumb calls are outside the guard. The original PSF license and upstream notices are retained.

- Unmodified dispatcher SHA-256: 389407b292f30c38a334599d2546ca1fea316b038a5252f985bbccfce6c8453b
- Modified dispatcher SHA-256: 5c0c2ca1b328f71f67b0f191d47417852811c01a02ba032284ed8e434fab5cb5
- Reproduction: automation/runtime_guard.py and prepare_runtime_v2.py
