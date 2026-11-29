STATUS 2026-11-29 01:10 GMT
Run: xvla_mix4 | step ~5,000/12,000 | 0.46 s/step | ETA 02:05
Loss @ ~4,500: total 0.034 | joint 0.004 | gripper 0.030
LR per group @400: vlm 9.97e-06, soft_prompts 9.97e-05, other 9.97e-05
Data: rc_mix_w4b | 6,024 episodes (89.9% of rc_mix_w4) | bolt_and_nut successes 388
REC: R | trackr_a 271 + trackr_b 800 recorded | ~58% recovery | 47/48 + 24/24 shards | no GPU | done; rc_mix_w5 merge running

SUMMARY (seeds 1–4, denoise 6, measure mode):
| model@step | mean | successes | kinematic stops | episodes >150 N | mean peak N | max /act |
|---|---|---|---|---|---|---|
| mix3@6000 (frozen) | 26.78 | 2/8 | 1 | 8/8 | 398 | 1,005 ms |
| mix4@2000 | 0.34 | 0/8 | 1 (plane:front) | 6/8 | 317 | 1,159 ms |

LEADER: mix3@6000 (selftest ALL PASS at denoise 6).

EVAL TABLE:
| model@step | task | seed | score | finished | steps | end_reason | act p50/p95 ms | max /act ms | peak N | gripper closed | tcp≤2cm | part moved |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mix4@2000 | tray | 1 | 0.00 | n | 1200 | failed | 823/905 | 933 | 695 | 84 | – | n |
| mix4@2000 | tray | 2 | 0.00 | n | 1200 | failed | 816/902 | 942 | 0 | 68 | – | n |
| mix4@2000 | tray | 3 | 1.01 | n | 1200 | failed | 849/884 | 896 | 366 | 69 | 65 | y |
| mix4@2000 | tray | 4 | 0.00 | n | 1200 | failed | 761/915 | 990 | 325 | 68 | – | y |
| mix4@2000 | bolt_nut | 1 | 0.00 | n | 1200 | failed | 903/953 | 1159 | 220 | 68 | – | y |
| mix4@2000 | bolt_nut | 2 | 0.00 | n | 764 | protective_stop | 834/927 | 946 | 238 | 84 | – | y |
| mix4@2000 | bolt_nut | 3 | 0.00 | n | 1200 | failed | 749/892 | 968 | 51 | 84 | – | n |
| mix4@2000 | bolt_nut | 4 | 1.67 | n | 1200 | failed | 746/846 | 1061 | 640 | 68 | 364 | y |

VIDEOS (480p):
- [tray seed 1](videos/xvla_mix4_002000_bolt_to_tray_1.mp4)
- [tray seed 2](videos/xvla_mix4_002000_bolt_to_tray_2.mp4)
- [tray seed 3](videos/xvla_mix4_002000_bolt_to_tray_3.mp4)
- [tray seed 4](videos/xvla_mix4_002000_bolt_to_tray_4.mp4)
- [bolt_nut seed 1](videos/xvla_mix4_002000_bolt_and_nut_to_fixture_1.mp4)
- [bolt_nut seed 2](videos/xvla_mix4_002000_bolt_and_nut_to_fixture_2.mp4)
- [bolt_nut seed 3](videos/xvla_mix4_002000_bolt_and_nut_to_fixture_3.mp4)
- [bolt_nut seed 4](videos/xvla_mix4_002000_bolt_and_nut_to_fixture_4.mp4)

ISSUES:
- mix4@2000 bolt_nut seed 2: kinematic stop plane:front at step 764. wrist_3 stayed at x≈0.947–0.95 m for the last ~8 steps; the governor lets any step through once the commanded target is already outside its 0.92 m margin. Proposed fix: when outside, allow only steps that move back inside. This is a runtime change, so it needs approval.
- mix4@2000 bolt_nut seed 1: one /act at 1,159 ms (over 1,100, under 1,200).
- Expected early in training (still at peak LR).

NEXT: mix4@4000 eval lands ~01:30 and every 2k after that. mix4@2000 seeds 5–12 + reworded are running (first best checkpoint). rc_mix_w5 = w4b + Track R merge, then a 3k fine-tune from the best mix4 checkpoint.
