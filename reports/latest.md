STATUS 2026-11-28 20:40 GMT
Run: xvla_mix4 not started (waiting for rc_mix_w4) | wrapper smoke `xvla_mix4_smoke` step 0/420 starting | sec/step pending | ETA mix4 start ~22:15
Loss @ step: n/a (no mix4 steps yet)
LR per group @400: pending (smoke run reaches step 400 ~20:55)
Data: rc_mix_w4 building | sim5 gen: 675 attempts, 206 recorded so far | bolt_and_nut successes 71 (target >=300) | filter kept: pending

EVAL TABLE (seeds 0-3, runtime fixes on, RC_SAFETY_STOP=enforce):
| model@step | task | seed | score | finished | steps | end_reason | act p50/p95 ms | peak N | gripper closed at step | part moved y/n |
|---|---|---|---|---|---|---|---|---|---|---|
| xvla_fresh_w3@4000 | bolt_and_nut_to_fixture | 0 | 0.97 | n | 1200 | failed | 725/760 | 43 | 68 | y |
| xvla_fresh_w3@4000 | bolt_and_nut_to_fixture | 1 | 0.0 | n | 1200 | failed | 812/953 | 397 | 68 | n |
| xvla_fresh_w3@4000 | bolt_and_nut_to_fixture | 2 | 1.0 | n | 1200 | failed | 921/1013 | 52 | 68 | y |
| xvla_fresh_w3@4000 | bolt_and_nut_to_fixture | 3 | 0.0 | n | 1200 | failed | 847/878 | 99 | 68 | n |
| xvla_fresh_w3@4000 | bolt_to_tray | 0 | 0.0 | n | 1200 | failed | 836/891 | 218 | 84 | n |
| xvla_fresh_w3@4000 | bolt_to_tray | 1 | 93.15 | y | 341 | success | 862/899 | 413 | 111 | y |
| xvla_fresh_w3@4000 | bolt_to_tray | 2 | 0.0 | n | 1200 | failed | 986/1017 | 247 | 120 | n |
| xvla_fresh_w3@4000 | bolt_to_tray | 3 | 0.0 | n | 1200 | failed | 821/852 | 380 | 546 | n |
| xvla_mix3@6000 | bolt_and_nut_to_fixture | 0 | 0.17 | n | 1200 | failed | 999/1139 | 208 | 80 | y |
| xvla_mix3@6000 | bolt_and_nut_to_fixture | 1 | 0.0 | n | 1200 | failed | 818/896 | 234 | 90 | n |
| xvla_mix3@6000 | bolt_and_nut_to_fixture | 2 | 0.05 | n | 1200 | failed | 788/907 | 179 | 77 | y |
| xvla_mix3@6000 | bolt_and_nut_to_fixture | 3 | 0.0 | n | 1200 | failed | 855/924 | 270 | 114 | n |
| xvla_mix3@6000 | bolt_to_tray | 0 | 0.0 | n | 808 | protective_stop | 778/865 | 707 | 50 | n |
| xvla_mix3@6000 | bolt_to_tray | 1 | 0.0 | n | 1200 | failed | 984/1048 | 303 | 261 | n |
| xvla_mix3@6000 | bolt_to_tray | 2 | 102.86 | y | 174 | success | 743/942 | 269 | 75 | y |
| xvla_mix3@6000 | bolt_to_tray | 3 | 0.0 | n | 211 | protective_stop | 761/826 | 782 | 78 | n |

SUMMARY:
- xvla_mix3@6000: mean 12.89, successes 1/8, 2 protective stops (speed:tcp 0.60/0.74 m/s after 707/782 N impacts). Selected as mix4 start + current candidate.
- xvla_fresh_w3@4000: mean 11.89, successes 1/8, 0 protective stops.

VIDEOS:
- xvla_fresh_w3@4000 bolt_and_nut_to_fixture s0: `/data/evals/xvla_fresh_w3/004000__bolt_and_nut_to_fixture__0.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_and_nut_to_fixture s1: `/data/evals/xvla_fresh_w3/004000__bolt_and_nut_to_fixture__1.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_and_nut_to_fixture s2: `/data/evals/xvla_fresh_w3/004000__bolt_and_nut_to_fixture__2.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_and_nut_to_fixture s3: `/data/evals/xvla_fresh_w3/004000__bolt_and_nut_to_fixture__3.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_to_tray s0: `/data/evals/xvla_fresh_w3/004000__bolt_to_tray__0.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_to_tray s1: `/data/evals/xvla_fresh_w3/004000__bolt_to_tray__1.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_to_tray s2: `/data/evals/xvla_fresh_w3/004000__bolt_to_tray__2.videos/episode-1.mp4`
- xvla_fresh_w3@4000 bolt_to_tray s3: `/data/evals/xvla_fresh_w3/004000__bolt_to_tray__3.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_and_nut_to_fixture s0: `/data/evals/xvla_mix3/006000__bolt_and_nut_to_fixture__0.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_and_nut_to_fixture s1: `/data/evals/xvla_mix3/006000__bolt_and_nut_to_fixture__1.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_and_nut_to_fixture s2: `/data/evals/xvla_mix3/006000__bolt_and_nut_to_fixture__2.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_and_nut_to_fixture s3: `/data/evals/xvla_mix3/006000__bolt_and_nut_to_fixture__3.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_to_tray s0: `/data/evals/xvla_mix3/006000__bolt_to_tray__0.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_to_tray s1: `/data/evals/xvla_mix3/006000__bolt_to_tray__1.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_to_tray s2: `/data/evals/xvla_mix3/006000__bolt_to_tray__2.videos/episode-1.mp4`
- xvla_mix3@6000 bolt_to_tray s3: `/data/evals/xvla_mix3/006000__bolt_to_tray__3.videos/episode-1.mp4`

ISSUES:
- Seeds: these baselines used seeds 0-3; your plan says 1-4. Running mix3@6000 on seed 4 now, so mix4 evals will use seeds 1-4.
- Force <=150 N (step 7): 13/16 baseline episodes exceed it, including both successes (269 N, 413 N). Needs a decision: strict 150 N, or "no protective stops and no worse than baseline".
- Gripper closes (measured opening <0.5) at steps 50-120 in 14/16 episodes; matches the early-close failure.
- Expert yield on Modal: ~27% on bolt_and_nut_to_fixture (target 300 successes may land at ~270 plus two-part x_ tasks).

NEXT: LR check from smoke (~20:55); generation done ~21:15; merge + safety filter ~22:00; xvla_mix4 starts ~22:15; first 2k eval ~23:30.
