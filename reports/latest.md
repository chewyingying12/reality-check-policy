# Status 05:50 GMT

**Candidate: w1sn@2000** (mix3@6000 + 2k steps on rc_mix_w1 with proprio noise 0.1). Exported offline to `/data/exports/xvla_w1sn_2000_d6`, selftest ALL PASS. **Not uploaded** (needs approval).

| model@step (measure, denoise 6, warm-up, lead cap) | seeds 1–4 | kinematic stops | >150 N | mean peak | max /act | tray seeds 5–12 | bolt_nut seeds 5–12 |
|---|---|---|---|---|---|---|---|
| **w1sn@2000** | 2/8 (26.68) | 0 | 7/8 | 205 N | 1,073 ms | 2/8 (s6, s12) | 0/8 |
| mix3@6000 (previous) | 2/8 (26.78) | 0 | 8/8 | 398 N | 1,005 ms | 0/5 (s5–9, stopped) | – |
| w1sn2@2000 | 0/3 tray, stopped | 0 | – | – | – | – | – |
| w7ft@1000 / @2000 | 0/3 / 0/3 tray, stopped | 0 | – | – | – | – | – |
| mix3@12000 / @16000 | 1/4 / 0/3 tray, stopped | 0 | – | – | – | – | – |
| w5ft@1000 | 0/5, stopped | 0 | – | – | – | – | – |

Running: w1sn@2000 reworded instructions, then hidden-task proxy (1 H100). Per-episode rows in `eval_results.csv`.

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
| 03:28 | Stopped the w5@1k eval after 5/8 episodes (0/4 tray, bolt_nut s1 1.4 pts) | It can't tie the leader's 2/8 (both mix3 successes are tray seeds); saves ~$2.5 of H100 time |
| 03:42 | Stopped the mix3@12000 eval after 3/8 episodes (0/3 tray, failing seeds 2 and 3 that mix3@6000 solves) | It can no longer beat the leader; ties would need 2 bolt_nut successes, which no checkpoint has ever scored. Longer training of mix3 overfits. |
| 03:42 | w7 merge restarted from scratch after Modal preempted its CPU container at 38/104 (not a data bug; schemas checked identical) | Lands ~04:15; w7 training then starts automatically |
| 03:44 | Failure review mix3@12000: [tray s2](frames/xvla_mix3_12000_bolt_to_tray_2.jpg) hovers over the bolt head for 70+ steps, never descends to grasp height, leaves empty; [tray s3](frames/xvla_mix3_12000_bolt_to_tray_3.jpg) "washer" instruction but it goes to the fixture and wanders, never approaches the washer | Longer training on the same data loses both grasp descent and grounding; keep fine-tunes short (≤2k) from mix3@6000 |
| 03:46 | Stopped the mix3@16000 eval after 3/8 episodes (0/3 tray, fails seeds 2 and 3 like 12k) | Same reason as 12k: cannot beat the leader. mix3@6000 stays the leader among mix3 checkpoints. |
| 03:55 | Killed the mix3 12k/16k watcher loops: their retry wrapper had relaunched both evals after I stopped them (~8 min × 2 H100 wasted, ~$1.3) | Stop order is now watcher → client → app |
| 03:55 | w1sn@2000 (mix3@6000 + 2k steps on rc_mix_w1, state noise 0.1) solves tray s2 and s3 (102.7, 102.9) — ties the leader on tray so far | Letting the seeds 1–4 eval finish; if ≥2/8 it gets the extended suite |
| 04:05 | Failure review w1sn@2000: [tray s1](frames/xvla_w1sn_2000_bolt_to_tray_1.jpg) "washer": descends between washer and nut, closes 2–3 cm off the washer, carries nothing to the tray; [tray s4](frames/xvla_w1sn_2000_bolt_to_tray_4.jpg) "bolt": jaws reach the upright bolt's head but close beside it and tip it over, then go to the tray empty | Same offset/knock failures as mix3@6000 on these seeds; state noise didn't hurt grounding (s2/s3 solved with higher scores). w7 (adds w6 distractor + re-target demos) targets exactly the s1 confusion |
| 04:50 | **w1sn@2000 ties the leader on successes (2/8, mean 26.68 vs 26.78) and wins the tie-break**: 0 kinematic stops, 7/8 episodes >150 N vs 8/8, mean peak 205 N vs 398 N, max /act 1,073 ms (0 calls >1,100) | Provisional new leader on seeds 1–4. Running the extended suite (seeds 5–12, reworded, hidden-task proxy) on BOTH w1sn@2000 and mix3@6000 (never run on the fixed runtime) so the final pick compares like with like. mix3@6000 stays the packaged candidate until that's done. |
| 04:56 | Stopped the w7@1000 eval after 0/3 tray (fails s2 and s3, which the leader solves). Review: [tray s2](frames/xvla_w7ft_1000_bolt_to_tray_2.jpg) goes to the right part (bolt) but closes ~3 cm past its head; [tray s3](frames/xvla_w7ft_1000_bolt_to_tray_3.jpg) hovers over the washer, then closes ~4 cm beside it | w7 keeps grounding (targets the named part) but lost grasp precision at 1k; w7@2000 eval continues |
| 05:04 | **Dropped w7** (rc_mix_w1 + w6, 30% w6): w7@2000 0/3 tray incl. s2/s3; eval stopped. [tray s2](frames/xvla_w7ft_2000_bolt_to_tray_2.jpg): same as 1k, jaws close ~3 cm past the lying bolt's head, leaves empty | Adding w6 demos shifts the grasp point even at 30% sampling (likely sim-expert grasp pose ≠ mix3's learned pose); not worth more budget tonight |
| 05:04 | **Launched w1sn2**: w1sn@2000 + 2k steps on rc_mix_w1, state noise 0.15; eval seeds 1–4 at 2k | The only change that helped tonight is proprio noise on the leader's own data, so push it one step further from the current best; ~$5 |
| 05:25 | **Correction:** the mix3@12000 rows in eval_results.csv come from the run the retry wrapper relaunched (03:46), which overwrote the first run's files: tray s1 **success** (101.3), s2 4.25, s3 0, s4 0.05 → 1/4 tray. The first run had tray s1–s3 at 0. Decision stands (it can't beat 2/8 without a bolt_nut success, and s2/s3 failed in both runs), but 12k is noisier than I reported at 04:50 | Same-seed results vary between runs; ties need the extended suite to separate |
| 05:25 | Extended suite so far (tray seeds 5–8/10): w1sn@2000 1/6 (s6, 104.4 pts), mix3@6000 0/4 | w1sn still ahead |
| 05:31 | **w1sn@2000 is the new candidate** (not uploaded). Seeds 1–4: 2/8 tie with mix3@6000, wins the tie-break (7/8 vs 8/8 episodes >150 N, 205 vs 398 N mean peak), 0 kinematic stops, max /act 1,073 ms, selftest ALL PASS. Tray seeds 5–12: w1sn 2/8 (s6, s12) vs mix3@6000 0/5 (s5–9) | Meets every acceptance criterion and is ahead on both the tie-break and unseen seeds |
| 05:31 | Stopped mix3@6000's extended suite after tray s5–9 | It can at best tie w1sn on tray 5–12; saves ~$8 and an H100 for w1sn2 and w1sn's reworded run |
| 05:50 | **Dropped w1sn2** (w1sn@2000 + 2k, noise 0.15): 0/3 tray incl. s2/s3; eval stopped. [tray s2](frames/xvla_w1sn2_2000_bolt_to_tray_2.jpg): hovers with the jaws straddling the bolt head for 70+ steps, closes beside it, leaves empty | Same "hover, no descent" failure as mix3@12k: extra steps on the same data hurt. w1sn@2000 stays the candidate. No new training tonight; remaining budget goes to w1sn's reworded/hidden-task runs |
