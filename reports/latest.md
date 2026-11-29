# Status 03:00 GMT (after the mix4@8000 eval)

| model@step | successes | kinematic stops | >150 N | mean peak | max /act | gripper closed (range, median) | closed_on_part |
|---|---|---|---|---|---|---|---|
| mix3@6000 (frozen leader) | 2/8 | 0 (lead-cap rerun) | 8/8 | 398 N | 1,005 ms | 75–261, 91 | – |
| mix4@6000 | 0/8 | 0 with lead cap (tray s3 rerun: success 93.9) | 3/8 | 162 N | 1,103 ms | 84–116, 100 | 2/8 |
| mix4@8000 | 0/8 | 0 | 4/8 | 164 N | 1,037 ms | 84–100, 84 | 1/8 |

## Failure review (frames: approach, close, close+20 steps, late)
- mix4@6000 tray s2 ([frames](frames/xvla_mix4_6000_bolt_to_tray_2.jpg)): closes ~2–3 cm beside the bolt shank (offset, timed close), then keeps reopening.
- mix4@6000 tray s1 ([frames](frames/xvla_mix4_6000_bolt_to_tray_1.jpg)): **wrong part**. Asked for the washer, it grasped the nut and carried it to the tray.
- mix4@6000 bolt_nut s2 ([frames](frames/xvla_mix4_6000_bolt_and_nut_to_fixture_2.jpg)): closed on the bolt, then lost it in transport and wandered far from the fixture.
- mix4@8000 tray s4 ([frames](frames/xvla_mix4_8000_bolt_to_tray_4.jpg)): closes ~3 cm off an upright bolt, knocks it over, and ends empty.
- mix4@8000 bolt_nut s1 ([frames](frames/xvla_mix4_8000_bolt_and_nut_to_fixture_1.jpg)): timed close (step 84) in empty space ~5 cm from the bolt; never touches a part.

Diagnosis: three failure types. **Timed close with a lateral offset** is the most common; then **wrong part**; then **dropped in transport**. Next changes: proprio noise/dropout (w5, running) for the timed close; w6 named-target distractor demos for the wrong part.

## Overnight decision log (2026-11-29, full autonomy from 02:15 GMT)

| time (GMT) | decision | why |
|---|---|---|
| 02:15 | Turned the 2 cm target-lead cap on (default `RC_GUARD_LEAD=0.02`) for all evals | Approved. Speed stops come from the target leading the contact-held flange by 4–6 cm; capped lead in the stop case: 5.7 → 2.0 cm. Selftest ALL PASS with it on |
| 02:15 | Reran the 3 earlier stop episodes with the cap on | Confirms that the cap removes those stops |
| 02:15 | w5 fine-tune init switched to mix3@6000 (was mix4@4000) | Approved. mix4 scored 0/8 at 2k, 4k and 6k |
| 02:20 | w5 adds proprio augmentation: state noise 0.1 std, state dropout 20% (replaced by the dataset mean) | Timer habit: the gripper closes at a fixed step regardless of where the TCP is. Takes away the proprio/timing shortcut so the policy relies on vision |
| 02:20 | Eval-only test: mix3@6000 with 8 executed actions per chunk (seeds 1–4) | More closed-loop grasping at no training cost. 8 actions/call ≈ 105 calls in the 90 s budget ≈ 840 steps; successes finish by about step 350 |
| 02:20 | Evals: one H100 per checkpoint, episodes in sequence, containers scale down 2 s after a job | No idle containers, under the $80 budget |
| 02:30 | Lead-cap reruns: mix4@4000 tray s2 0 stops (0.00), mix4@6000 tray s3 **success 93.9, no stop** (was a speed stop), mix3@6000 bolt_nut s3 0 stops (0.00) | The cap removes the speed stops; it stays on |
| 02:30 | w5 trains on `rc_mix_w5raw` and excludes the 675 unsafe/compat episodes at load time (`--safe-only`) instead of rewriting a filtered copy | Same data, but saves ~80 min of metadata rewriting. Track R = episodes ≥6699 (912 eps), 18% of sampling weight |
| 02:45 | **Dropped mix4** after 8k (0/8 at 2k, 4k, 6k; 0/6 at 8k so far); no 10k/12k evals | Not improving, and its first closes are still timed rather than visual; saves ~2 H100 evals |
| 02:45 | **Dropped 8-action chunks** (mix3@6000 n8: tray s1 and s3 hit the 90 s `/act` budget, s2 succeeded) | Twice the calls at ~0.8 s each won't fit in 90 s; 16 stays |
| 02:45 | w6 also trains on its raw merge with load-time exclusion | Same reason as w5 |
| 02:55 | **Resolution check: not changed tonight.** All 3 cameras (wrist included) are 640×360 and are resize-padded to 224×224, so the policy sees 224×126 px. A bolt is ~20 px wide, and a 1 cm offset is a few px | This plausibly limits final-cm precision. Higher input resolution would multiply vision tokens and push `/act` (~0.8 s) past 1.2 s. A centre-cropped wrist view would need new data processing plus a retrain, too much for one night. Noted for after the deadline |

Previous status: [status_20261129_0230.md](status_20261129_0230.md)
