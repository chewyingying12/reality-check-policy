STATUS 2026-11-29 02:00 GMT — mix4@4000 eval (seeds 1–4, measure, denoise 6, warm-up; launched 01:02, before the governor fix)

| model@step | mean | successes | kinematic stops | >150 N | mean peak N | max /act | gripper closed (min–max, median) | closed_on_part |
|---|---|---|---|---|---|---|---|---|
| mix3@6000 (frozen) | 26.78 | 2/8 | 1 (fixed in rerun) | 8/8 | 398 | 1,005 ms | 75–261, 90 | – |
| mix4@2000 | 0.34 | 0/8 | 1 (fixed in rerun) | 6/8 | 317 | 1,159 ms | 68–84, 68.5 | – |
| mix4@4000 | 0.02 | 0/8 | 1 (speed:tcp 0.611 m/s, tray s2, step 1173) | 1/8 | 123 | 1,041 ms | 52–84, 70 | 0/8 |

LEADER: mix3@6000.
ISSUES: mix4 regressed at 4k: gripper still closes on a timer (steps 52–84), closes empty in 8/8, TCP never within 2 cm of the grasp point. Lower force (123 N mean) because it rarely touches the part.
NEXT: mix4@6000 eval running; 8k/10k/12k follow (one H100 per checkpoint from 8k). w5 merge in progress; w5 fine-tune from mix4@4000 as instructed. w6 generation running (w6a tray+distractors 64 shards, w6b other tasks 10, w6c new combos 30; ~1,500 eps). Hidden-task proxy holdout: w6n_washer_hole, w6n_nut_tray_bolt_hole.
