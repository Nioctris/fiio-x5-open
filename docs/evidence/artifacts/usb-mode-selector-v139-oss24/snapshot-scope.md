# Focused source snapshot scope

The immutable v138 package's `source-current/` is the baseline. This staging
snapshot copies that content excluding generated Python bytecode, then overlays
all current v139-relevant source, host tooling, tests, analysis, ledger and
v138 evidence files. The matching complete delta is
`source-v138-to-v139.patch`.

The snapshot deliberately is not a whole working-tree export: unrelated current
experiments and historical line-ending noise are excluded. This is intentional
and does not claim that the snapshot alone reproduces the entire repository.
