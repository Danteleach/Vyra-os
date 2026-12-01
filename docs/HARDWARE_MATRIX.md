# Vyra Hardware Compatibility Matrix

Do not mark a model certified based on family name alone. Record exact CPU, GPU, Wi-Fi, audio, BIOS/UEFI, RAM, and storage configuration.

| Device / exact model | CPU | iGPU | dGPU | Wi-Fi | Audio | Suspend/resume | Arena | Status |
|---|---|---|---|---|---|---|---|---|
| HP Victus (exact SKU pending) | Unknown | Unknown | Unknown | Unknown | Unknown | Not tested | Not tested | UNTESTED |
| Entry-level i3/equivalent, 8GB | Unknown | Unknown | N/A/Unknown | Unknown | Unknown | Not tested | Not tested | UNTESTED |
| Retroid Pocket 5 (Snapdragon 865 / Adreno 650, 8 GB, 5.5" 1080p AMOLED) | SD865 (SM8250) — mainline, ROCKNIX boots it | Adreno 650 — Freedreno GL + Turnip Vulkan (ROCKNIX) | N/A | Wi-Fi 6 — working under ROCKNIX | UNVERIFIED in Vyra records | Not tested | Not tested (Arena launcher is the handheld-first shell; no ARM64 Vyra image exists yet) | NOT TESTED |

## Certification statuses
- NOT TESTED
- IN TEST
- PASS
- PASS WITH LIMITATIONS
- FAIL
- BLOCKED

A family-level statement is not a substitute for an exact configuration test.
