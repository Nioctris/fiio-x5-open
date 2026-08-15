# Source snapshot scope

`source-current/` is a focused audit snapshot rather than a whole-Rockbox source
export. It starts with the v137 package snapshot (excluding its undeclared
bytecode cache) and contains every v138-changed file plus the direct diagnostic,
record parser, monitor, host protocol, verifier and test inputs used to review
v138.

`source-v137-to-v138.patch` is generated over every file in this snapshot. A
file absent from the v137 snapshot is emitted as a `/dev/null` addition. The
snapshot intentionally does not claim that `verify-port.py` can rebuild or run
standalone without the full current working tree; `verify-port.log` is retained
as evidence from the named immutable build directories.

This boundary is explicit because the working X5 port has user/untracked source
and line-ending noise. The package attests the reviewed delta and build outputs,
not a clean-git reconstruction of the entire port.
