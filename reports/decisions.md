# Overnight decision log (2026-11-29, full autonomy from 02:15 GMT)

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
| 03:12 | Stopped the last w6b generation container (1 shard of 10 still running); w6 = 64 + 9 + 30 shards, ~1,400 recorded episodes | At the ~1,500 cap anyway. Waiting cost CPU time and held up the w6 merge (~50 min) that the w6 fine-tune needs before 07:00 |
| 03:12 | Spend check: $18.0 in the 02:00–03:00 hour | Projected rest of night: w5 evals ~$16, w6 merge + 3k fine-tune ~$4, w6 evals ~$16, extended evals only for checkpoints ≥2/8. That keeps the total under $80 |
| 03:35 | **Dropped w5** (fine-tune of mix3@6000 on w4 + Track R): 0/6 tray episodes at 1k, 2k and 3k, including seeds 2 and 3 that mix3 solves. Stopped the 2k/3k evals early; 1k finishes | Frames: on tray s2 ("Place the bolt…") both 1k and 3k grasp the **nut** instead of the bolt. Fine-tuning on w4 broke instruction grounding. mix4 (also w4 data) was 0/8 at every checkpoint, so the sim5 new-expert data in w4 is the common factor |
| 03:35 | **Stopped the w6 merge onto w5raw.** w6 data now goes onto **rc_mix_w1** (mix3's own training data, per its train_config) as `rc_mix_w7raw` → 2k fine-tune from mix3@6000, w6 at 30% sampling, proprio noise 0.1, no grip-weight/oversampling (mix3 trained without them) | Keep the leader's distribution and add only the targeted demos (named target plus distractor, wrong-part re-target, recovery) that address the wrong-part failures |
| 03:35 | **New run `xvla_w1sn`:** mix3@6000 + 2k steps on rc_mix_w1 with proprio noise 0.1 only | Cheapest test of the timer-habit fix on known-good data (no merge wait). State dropout is left out; it is the most drastic change in w5 |
| 03:35 | **Eval mix3@12000 and @16000** (seeds 1–4, fixed runtime) | They exist but were never evaluated on the current engine; same data as the leader, no training cost |
| 03:30 | Stopped the w5@1k eval after 5/8 episodes (0/4 tray, bolt_nut s1 1.4 pts) | It can't tie the leader's 2/8 (both mix3 successes are tray seeds); saves ~$2.5 of H100 time |
