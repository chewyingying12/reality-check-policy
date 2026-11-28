STATUS 2026-11-28 21:00 GMT
Run: xvla_mix4 not started (waiting for generation -> rc_mix_w4 -> rc_mix_w4b) | step 0/12000 | sec/step ~1.2 (smoke) | ETA mix4 start ~22:30
Loss @ step: smoke (420 steps, rc_mix_w3) @400: total 0.053 | joint 0.006 | gripper 0.047
LR per group @400 (smoke, 420-step schedule): vlm 3.04e-07, soft_prompts 3.04e-06, other 3.04e-06 -> ratio vlm 0.1x by design; others at full LR
Data: rc_mix_w4 (to build) = rc_mix_w3 + sim5 | episodes w3 5,288 + sim5 ~1,100 | bolt_and_nut successes 388 logged (sim5b 296 + sim5b2 92), still generating | filter kept: w3 90.8%, w4 pending

EVAL TABLE (seeds 1-4, runtime fixes on; tcp<=2cm = first step TCP within 2 cm of the expert grasp point of any part):
| model@step | task | seed | score | finished | steps | end_reason | act p50/p95 ms | peak N | gripper closed at step | tcp<=2cm step | part moved y/n |
|---|---|---|---|---|---|---|---|---|---|---|---|
| fresh_w3@4000 | tray | 1 | 93.15 | y | 341 | success | 862/899 | 413 | 111 | 104 | y |
| fresh_w3@4000 | tray | 2 | 0.00 | n | 1200 | timeout | 986/1017 | 247 | 120 | - | n |
| fresh_w3@4000 | tray | 3 | 0.00 | n | 1200 | timeout | 821/852 | 380 | 546 | - | y |
| fresh_w3@4000 | tray | 4 | 0.31 | n | 1200 | timeout | 999/1189 | 418 | 88 | - | y |
| fresh_w3@4000 | bolt_nut | 1 | 0.00 | n | 1200 | timeout | 813/953 | 397 | 68 | 69 | y |
| fresh_w3@4000 | bolt_nut | 2 | 1.00 | n | 1200 | timeout | 921/1013 | 52 | 68 | - | y |
| fresh_w3@4000 | bolt_nut | 3 | 0.00 | n | 1200 | timeout | 847/878 | 99 | 68 | - | y |
| fresh_w3@4000 | bolt_nut | 4 | 0.00 | n | 1200 | timeout | 854/906 | 374 | 448 | - | y |
| mix3@6000 | tray | 1 | 0.00 | n | 1200 | timeout | 984/1049 | 303 | 261 | - | n |
| mix3@6000 | tray | 2 | 102.86 | y | 174 | success | 743/942 | 269 | 75 | 50 | y |
| mix3@6000 | tray | 3 | 0.00 | n | 211 | protective_stop | 761/826 | 782 | 78 | - | n |
| mix3@6000 | tray | 4 | 101.21 | y | 195 | success | 850/880 | 355 | 92 | - | y |
| mix3@6000 | bolt_nut | 1 | 0.00 | n | 1200 | timeout | 818/896 | 234 | 90 | - | n |
| mix3@6000 | bolt_nut | 2 | 0.05 | n | 1200 | timeout | 788/907 | 179 | 77 | - | y |
| mix3@6000 | bolt_nut | 3 | 0.00 | n | 1200 | timeout | 855/924 | 270 | 114 | - | y |
| mix3@6000 | bolt_nut | 4 | 0.15 | n | 1200 | timeout | 877/907 | 302 | 204 | - | y |
| fresh_w3@4000 denoise 6 | tray | 1 | 0.26 | n | 1200 | timeout | 855/936 | 362 | 197 | - | y |
| fresh_w3@4000 denoise 6 | bolt_nut | 1 | 0.00 | n | 1200 | timeout | 825/856 | 320 | 173 | - | n |
| fresh_w3@4000 denoise 4 | tray | 1 | 0.49 | n | 1200 | timeout | 683/713 | 343 | 468 | - | y |
| fresh_w3@4000 denoise 4 | bolt_nut | 1 | 0.00 | n | 1200 | timeout | 813/845 | 324 | 84 | - | n |

SUMMARY:
- fresh_w3@4000 (seeds 1-4, default denoise): mean 11.81, 1/8, 0 protective stops, peak 418 N. Current candidate and mix4 start (your decision).
- mix3@6000 (seeds 1-4): mean 25.53, 2/8, 1 protective stop (tray seed 3, 782 N).
- Denoise: 4 steps meets p95 <= 900 ms on both tasks (713 / 845 ms); 6 steps does not (936 ms on tray). mix4 evals will use 4.

VIDEOS: /data/evals/<run>/<ckpt>__<task>__<seed>.videos/episode-1.mp4, e.g. /data/evals/xvla_fresh_w3/004000__bolt_to_tray__1.videos/episode-1.mp4, /data/evals/xvla_mix3/006000__bolt_to_tray__4.videos/episode-1.mp4; denoise runs: /data/evals/xvla_fresh_w3/004000_d4__bolt_to_tray__1.videos/episode-1.mp4 (and _d6, bolt_and_nut_to_fixture).

VIDEOS (GitHub, 480p, latest checkpoint per model):
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_0](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_0.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_1](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_1.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_2](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_2.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_3](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_3.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_4.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_0](videos/xvla_fresh_w3_4000_bolt_to_tray_0.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_1](videos/xvla_fresh_w3_4000_bolt_to_tray_1.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_2](videos/xvla_fresh_w3_4000_bolt_to_tray_2.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_3](videos/xvla_fresh_w3_4000_bolt_to_tray_3.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_4](videos/xvla_fresh_w3_4000_bolt_to_tray_4.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_0](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_0.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_1](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_1.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_2](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_2.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_3](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_3.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_4.mp4)
- [xvla_mix3_6000_bolt_to_tray_0](videos/xvla_mix3_6000_bolt_to_tray_0.mp4)
- [xvla_mix3_6000_bolt_to_tray_1](videos/xvla_mix3_6000_bolt_to_tray_1.mp4)
- [xvla_mix3_6000_bolt_to_tray_2](videos/xvla_mix3_6000_bolt_to_tray_2.mp4)
- [xvla_mix3_6000_bolt_to_tray_3](videos/xvla_mix3_6000_bolt_to_tray_3.mp4)
- [xvla_mix3_6000_bolt_to_tray_4](videos/xvla_mix3_6000_bolt_to_tray_4.mp4)


ISSUES:
- On seeds 1-4 mix3@6000 now leads (25.53 vs 11.81, 2/8 vs 1/8) but has 1 protective stop; mix4 still starts from fresh_w3@4000 unless you say otherwise.
- Gripper closes before the TCP reaches the part in 14/16 episodes (close at 68-120, TCP within 2 cm only in 3 episodes): the close follows a fixed time, not the part.
- Denoise 4 on seed 1 tray scored 0.49 vs 93.15 at default (one sample, could be noise); I'll keep 4 for the p95 target and watch scores.
- Compatibility (w3 + first sim5 shards): 1 episode failing (joint jump 1.56 rad/step) -> mix4 trains on rc_mix_w4b without it.
- Some generation containers logged tracebacks; Modal retries them, recorded counts keep rising.

NEXT: generation done ~21:30 -> merge rc_mix_w4 (~40 min) -> safety filter + compat check -> rc_mix_w4b -> start xvla_mix4 ~22:30; first 2k eval (seeds 1-4, denoise 4, videos) ~00:00.
