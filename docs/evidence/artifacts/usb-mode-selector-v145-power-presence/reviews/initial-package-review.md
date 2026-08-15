# Initial v145 package review

Date: 2026-07-25
Reviewer: read-only `analysis.x5-overnight-analyst`
Verdict: **NO-GO before manifest finalization**

Blockers found:

1. the copied v144 focused test was not self-contained because its exact
   `button.h`, X5 `button-target.h` and `queue.h` inputs were absent;
2. the directly relevant modified `i2c-jz4760.c` backend was absent despite
   evidence claims about its result and unbounded receive wait;
3. the README phrase “There is no shutdown policy in v145” was broader than the
   intended claim because generic Rockbox power-off machinery remains linked.

Validated before the block: canonical payload hashes/sizes, exact two-object
application scope, zero bootloader-object delta, classifier/read/get compiled
behavior, ZIP/ELF/NAND safety and no hardware/live content.

Corrective action copied and transcripted the four missing dependency sources,
reran all three focused tests from `source-current/`, declared those inputs in
`DEPENDENCIES.txt`/`snapshot-scope.md`, and narrowed the README to say v145 adds
no classifier-driven or power-presence shutdown policy. This initial NO-GO does
not authorize hardware or package finalization by itself.
