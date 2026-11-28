STATUS 2026-11-28 23:20 GMT
Run: xvla_mix4 not started (rc_mix_w4b build running) | step 0/12000 | ETA start ~23:40, first 2k eval ~01:00
Loss @ step: xvla_rtest (go/no-go test) @350 total 0.041 | joint/gripper split not in the console log
LR per group @400: reported at 21:00 (vlm 0.1x, soft_prompts 1x, other 1x)
Data: rc_mix_w4 | episodes 6,699 | bolt_and_nut successes 388 | safety filter kept 89.9% (6,024); compat check: 1 more excluded
REC: R | ~1,150 planned / 271 recorded in trackr_a (+ trackr_b running) | ~58% recovery | trackr_a 47/48, trackr_b 2/24 shards written | no GPU (CPU) | ETA trackr_b ~00:30

COMPAT (rc_mix_w4):
| source | episodes | passed | excluded | reason |
|---|---|---|---|---|
| event-sim waves 1-3 | 4,026 | 4,025 | 1 | joint jump 1.56 rad/step |
| event-sim sim4 regrasp | 381 | 381 | 0 | - |
| real (x5) | 450 | 450 | 0 | - |
| friend's MuJoCo | 431 | 431 | 0 | - |
| new expert sim5 | 1,411 | 1,411 | 0 | - |

EVAL TABLE (seeds 1-4, denoise 6, measure mode, runtime fixes on; reopen/held = reopens after an empty close / later closes that held something):
| model@step | task | seed | score | finished | steps | end_reason | act p50/p95 ms | act max ms | peak N | gripper closed at step | tcp<=2cm step | reopen/held | part moved y/n |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rtest@000500_d6 | tray | 1 | 0.00 | n | 1200 | failed | 823/858 | 886 | 644 | 86 | – | 3/4 | y |
| rtest@000500_d6 | tray | 2 | 0.23 | n | 1200 | failed | 800/832 | 933 | 567 | 203 | – | 0/0 | y |
| rtest@000500_d6 | tray | 3 | 0.52 | n | 1200 | failed | 682/788 | 879 | 506 | 69 | – | 6/4 | y |
| rtest@000500_d6 | tray | 4 | 77.94 | y | 979 | success | 774/860 | 911 | 458 | 104 | 874 | 0/0 | y |
| rtest@000500_d6 | bolt_nut | 1 | 0.00 | n | 1200 | failed | 842/928 | 1134 | 408 | 111 | – | 4/2 | n |
| rtest@000500_d6 | bolt_nut | 2 | 0.00 | n | 1200 | failed | 918/958 | 1002 | 141 | 107 | – | 0/0 | y |
| rtest@000500_d6 | bolt_nut | 3 | 0.00 | n | 1200 | failed | 714/757 | 822 | 460 | 74 | – | 2/2 | n |
| rtest@000500_d6 | bolt_nut | 4 | 0.00 | n | 1200 | failed | 701/745 | 812 | 133 | 88 | – | 0/0 | y |
| fresh_w3@004000_d6 | tray | 1 | 0.66 | n | 1200 | failed | 787/914 | 956 | 372 | 388 | – | 5/2 | y |
| fresh_w3@004000_d6 | tray | 2 | 0.00 | n | 1200 | failed | 896/1018 | 1050 | 190 | 194 | – | 2/0 | n |
| fresh_w3@004000_d6 | tray | 3 | 0.00 | n | 1200 | failed | 686/710 | 764 | 408 | 68 | – | 4/0 | y |
| fresh_w3@004000_d6 | tray | 4 | 0.00 | n | 1200 | failed | 730/922 | 936 | 329 | 259 | – | 1/0 | n |
| fresh_w3@004000_d6 | bolt_nut | 1 | 0.00 | n | 1200 | failed | 895/1044 | 1203 | 178 | 83 | – | 0/0 | y |
| fresh_w3@004000_d6 | bolt_nut | 2 | 0.00 | n | 1200 | failed | 936/1042 | 1343 | 365 | 100 | – | 2/0 | y |
| fresh_w3@004000_d6 | bolt_nut | 3 | 0.00 | n | 1200 | failed | 695/727 | 776 | 438 | 109 | 245 | 0/0 | y |
| fresh_w3@004000_d6 | bolt_nut | 4 | 0.00 | n | 1200 | failed | 748/853 | 902 | 227 | 92 | 67 | 1/0 | y |
| mix3@006000_d6 | tray | 1 | 1.85 | n | 1200 | failed | 846/938 | 952 | 334 | 185 | – | 0/0 | y |
| mix3@006000_d6 | tray | 2 | 102.94 | y | 173 | success | 694/788 | 788 | 225 | 80 | 78 | 0/0 | y |
| mix3@006000_d6 | tray | 3 | 102.78 | y | 175 | success | 935/955 | 955 | 396 | 77 | 46 | 0/0 | y |
| mix3@006000_d6 | tray | 4 | 4.22 | n | 1200 | failed | 809/839 | 876 | 669 | 113 | – | 1/0 | y |
| mix3@006000_d6 | bolt_nut | 1 | 0.00 | n | 1200 | failed | 832/880 | 1005 | 321 | 148 | – | 0/0 | n |
| mix3@006000_d6 | bolt_nut | 2 | 0.66 | n | 1200 | failed | 853/957 | 991 | 273 | 90 | 60 | 0/0 | y |
| mix3@006000_d6 | bolt_nut | 3 | 1.58 | n | 681 | protective_stop | 829/922 | 939 | 704 | 193 | 44 | 0/0 | y |
| mix3@006000_d6 | bolt_nut | 4 | 0.21 | n | 1200 | failed | 776/840 | 964 | 259 | 225 | – | 0/0 | y |

SUMMARY:
- rtest@500 (d6): mean 9.84, successes 1/8, kinematic stops 0, >150 N 6/8, mean peak 415 N, max /act 1134 ms
- fresh_w3@4000 (d6): mean 0.08, successes 0/8, kinematic stops 0, >150 N 8/8, mean peak 313 N, max /act 1343 ms
- mix3@6000 (d6): mean 26.78, successes 2/8, kinematic stops 1, >150 N 8/8, mean peak 398 N, max /act 1005 ms

GO/NO-GO (Track R, 500-step test vs fresh_w3@4000, both d6, measure):
| model | closed before TCP<=2 cm | reopens after empty close | episodes with a held regrasp after reopen | successes | kinematic stops |
|---|---|---|---|---|---|
| rtest@500 | 8/8 | 15 | 4/8 | 1/8 | 0 |
| fresh_w3@4000 | 7/8 | 15 | 1/8 | 0/8 | 0 |
Decision: GO by the approved rule (regrasp-after-reopen 4/8 vs 1/8, 0 kinematic stops). Close-before-arrival did not drop (8/8 vs 7/8).

LATENCY (>1.2 s spikes): not other jobs (each eval has its own H100; nvidia-smi showed no other process), not the first call (warm-up calls 660-890 ms; the rtest spike was call 73 of 75), not instruction length (same instructions ran 694 vs 936 ms p50 in different containers). The same two bolt_nut episodes rerun with warm-up: max 845/847 ms, 0 calls >1,100 ms. Inside the policy, 97% of each call is model inference with GPU utilisation 0-4% at full clock, so X-VLA inference is CPU/launch-bound and spikes follow host CPU jitter. HTTP overhead is 3 ms.

VIDEOS: /data/evals/xvla_rtest/000500_d6__<task>__<seed>.videos/episode-1.mp4; /data/evals/xvla_fresh_w3/004000_d6__...; /data/evals/xvla_mix3/006000_d6__...

GitHub videos (480p, latest checkpoint per model, default denoise):
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_0.mp4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_0.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_1.mp4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_1.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_2.mp4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_2.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_3.mp4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_3.mp4)
- [xvla_fresh_w3_4000_bolt_and_nut_to_fixture_4.mp4](videos/xvla_fresh_w3_4000_bolt_and_nut_to_fixture_4.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_0.mp4](videos/xvla_fresh_w3_4000_bolt_to_tray_0.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_1.mp4](videos/xvla_fresh_w3_4000_bolt_to_tray_1.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_2.mp4](videos/xvla_fresh_w3_4000_bolt_to_tray_2.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_3.mp4](videos/xvla_fresh_w3_4000_bolt_to_tray_3.mp4)
- [xvla_fresh_w3_4000_bolt_to_tray_4.mp4](videos/xvla_fresh_w3_4000_bolt_to_tray_4.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_0.mp4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_0.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_1.mp4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_1.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_2.mp4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_2.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_3.mp4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_3.mp4)
- [xvla_mix3_6000_bolt_and_nut_to_fixture_4.mp4](videos/xvla_mix3_6000_bolt_and_nut_to_fixture_4.mp4)
- [xvla_mix3_6000_bolt_to_tray_0.mp4](videos/xvla_mix3_6000_bolt_to_tray_0.mp4)
- [xvla_mix3_6000_bolt_to_tray_1.mp4](videos/xvla_mix3_6000_bolt_to_tray_1.mp4)
- [xvla_mix3_6000_bolt_to_tray_2.mp4](videos/xvla_mix3_6000_bolt_to_tray_2.mp4)
- [xvla_mix3_6000_bolt_to_tray_3.mp4](videos/xvla_mix3_6000_bolt_to_tray_3.mp4)
- [xvla_mix3_6000_bolt_to_tray_4.mp4](videos/xvla_mix3_6000_bolt_to_tray_4.mp4)

ISSUES:
- Current candidate mix3@6000 has 1 kinematic stop on seeds 1-4 at d6 (bolt_nut seed 3, speed:tcp 0.616 m/s).
- Decision: capture the X-VLA denoise loop in CUDA graphs / torch.compile to cut CPU-bound latency and spikes (needs a runtime code change and a selftest). Yes/no?
- trackr_b is slow: 2 of 24 shards written so far.

NEXT: mix4 starts when w4b is built (~23:40); 2k eval ~01:00. GO: build rc_mix_w5 = w4b + Track R (15-20% weight) once trackr_b finishes (~00:30), then 3k-step fine-tune from the best mix4 checkpoint on a separate H100.
