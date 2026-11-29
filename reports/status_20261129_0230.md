STATUS 2026-11-29 02:30 GMT — mix4@6000 eval (seeds 1–4, measure, denoise 6, warm-up, governor fix on)

| model@step | mean | successes | kinematic stops | >150 N | mean peak N | max /act | calls >1,100 ms | gripper closed (range, median) | closed_on_part |
|---|---|---|---|---|---|---|---|---|---|
| mix3@6000 (frozen) | 26.78 | 2/8 | 1 | 8/8 | 398 | 1,005 | 0 | 75–261, 91 | – |
| mix4@4000 | 0.02 | 0/8 | 1 | 1/8 | 123 | 1,041 | 0 | 52–84, 70 | 0/8 |
| mix4@6000 | 0.16 | 0/8 | 1 (speed:tcp 0.608, tray s3, step 633) | 3/8 | 162 | 1,103 | 2 | 84–116, 100 | 2/8 |

LEADER: mix3@6000.
ISSUES: speed stops come from the commanded target leading the real flange by 4–6 cm while the arm is held by contact; when it frees, the arm snaps to the target (commanded 0.25 m/s, actual 0.61 m/s). The 0.42 m/s clamp only limits commanded speed. Proposed fix (needs approval): cap target lead at ~2 cm at the flange.
NEXT: mix4@8000 eval running (one H100). w5 filter running, then w5 fine-tune from mix4@4000. w6 generation running.
