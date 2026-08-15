# v112 rejected stimulus capture

`boot1-pair1.csv` contains 104 samples from Pair 1, SHA-256
`0ff5be3bf80232372ad8a85bf1f6eeae42acbc8588731ff94b64c7c111cbb8b8`.

This dataset is **rejected and must not be used for classification**.
`beep_play()` generated repeated square-wave starts/stops that the user heard
as crackling rather than a clean pulse. GPIO2 alternated across `1798..3598`,
so the stimulus disturbed even the presence signal. Recovery then left the DAC
buzzing until a physical reboot returned the player to ROM `601a:4760`.

AXP192 original/final fields still matched in every completed row; the failure
was in audio stimulus/recovery behavior, not PMIC restoration. v112 must not be
relaunched. Classification remains `UNKNOWN`.
