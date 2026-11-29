STATUS 2026-11-29 01:30 GMT — governor fix check (measure mode, denoise 6, warm-up)

| run | score | steps | end | kinematic stops | peak N | max /act | max joint-origin x | gripper closed |
|---|---|---|---|---|---|---|---|---|
| mix4@2000 bolt_nut s2 (was plane:front stop @764) | 0.00 | 1200 | timeout | 0 | 347 | 897 ms | 0.908 m | 85 |
| mix3@6000 bolt_nut s3 (was speed stop) | 0.00 | 1200 | timeout | 0 | 230 | 859 ms | 0.920 m (held at margin) | 127 |

Selftest with fix (mix3@6000 export, offline, denoise 6): ALL PASS.
Gripper-close spread mix4@2000 (seeds 1-4): 68–84, median 68.5 → timer habit persists.
LEADER: mix3@6000. NEXT: mix4@4000/6000 evals running; w5 merge rebuilt (w4 + Track R, then w4 exclusions).
