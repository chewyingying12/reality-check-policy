# Overnight decision log (2026-11-29, full autonomy from 02:15 GMT)

| time (GMT) | decision | why |
|---|---|---|
| 02:15 | Turned the 2 cm target-lead cap on (default `RC_GUARD_LEAD=0.02`) for all evals | Approved. Speed stops come from the target leading the contact-held flange by 4–6 cm; capped lead in the stop case: 5.7 → 2.0 cm. Selftest ALL PASS with it on |
| 02:15 | Reran the 3 earlier stop episodes with the cap on | Confirms that the cap removes those stops |
| 02:15 | w5 fine-tune init switched to mix3@6000 (was mix4@4000) | Approved. mix4 scored 0/8 at 2k, 4k and 6k |
| 02:20 | w5 adds proprio augmentation: state noise 0.1 std, state dropout 20% (replaced by the dataset mean) | Timer habit: the gripper closes at a fixed step regardless of where the TCP is. Takes away the proprio/timing shortcut so the policy relies on vision |
| 02:20 | Eval-only test: mix3@6000 with 8 executed actions per chunk (seeds 1–4) | More closed-loop grasping at no training cost. 8 actions/call ≈ 105 calls in the 90 s budget ≈ 840 steps; successes finish by about step 350 |
| 02:20 | Evals: one H100 per checkpoint, episodes in sequence, containers scale down 2 s after a job | No idle containers, under the $80 budget |
