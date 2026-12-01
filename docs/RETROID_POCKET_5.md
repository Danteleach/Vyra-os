# Retroid Pocket 5 — Vyra compatibility record (build 29)

The owner uploaded the Retroid Pocket 5 user manual (2026-11-30) and
asked for compatibility with the device to be finished on build 29.
This is the compatibility record: the device's specs, what mainline
Linux already proves, what Vyra OS has and has not done, and the
porting plan. **Vyra OS does not boot on the Retroid Pocket 5 today.**
Nothing in this record claims otherwise.

## The device

| Field | Value |
|---|---|
| Device | Retroid Pocket 5 (Retroid / Moorechip), released Nov 2024, $219 at launch |
| SoC | Qualcomm Snapdragon 865 (SM8250, codename kona), 7 nm |
| CPU | 1x Cortex-A77 @ 2.84 GHz + 3x Cortex-A77 @ 2.4 GHz + 4x Cortex-A55 @ 1.8 GHz |
| GPU | Qualcomm Adreno 650 |
| RAM | 8 GB LPDDR4x @ 2133 MHz |
| Storage | 128 GB UFS 3.1 + microSD (TF card) |
| Display | 5.5 inch 1920x1080 AMOLED, 500 nits, 16:9 |
| Video out | DisplayPort 1080p60 over USB-C |
| Connectivity | Wi-Fi 6 + Bluetooth 5.1, USB Type-C, 3.5 mm audio jack |
| Battery | 5000 mAh, 27 W charging |
| Cooling | Active cooling (fan) |
| Size / weight | 199.2 x 78.5 x 15.6 mm, 280 g |
| Controls | D-Pad, A/B/X/Y, left + right Hall analog sticks (L3/R3), L1/R1, L2/R2 analog triggers, Select, Start, Home, Back, Volume +/-, Power |
| OS shipped | Android 13 |

Specs from the owner's manual
(`workspace/user/files/S4a50c7a40899494bbd8b7048daa705f7V_0_5nif.pdf`)
+ RetroDex / Liliputing listings, checked 2026-11-30.

## What mainline Linux already proves

This is the good news: the Pocket 5 is one of the best-supported
handhelds in mainline Linux, because Retroid shipped an open kernel
and the SM8250 is a mainline SoC.

- **ROCKNIX supports it outright.** The ROCKNIX device page lists the
  Retroid Pocket 5 as: Qualcomm SD865 (SM8250), Mainline Linux,
  Freedreno (GL), Turnip (Vulkan), Sway + EmulationStation. Working,
  per that page: Wi-Fi (toggle in EmulationStation), Bluetooth audio +
  controllers, fan control (global / per-system / per-game), joystick
  LEDs (colour / battery-level / off), rumble (toggle), the gamepad
  (auto-detected, RetroArch hotkeys auto-configured), touchscreen
  (evdev name `8746:1:RetroidPocket_RDS_Touchscreen`). Install: the
  SM8250 nightly image + OpenABL (backup ABL, flash OpenABL, pick the
  RP5 model in the OpenABL menu).
- **postmarketOS** lists the device (`retroidpocket-rp5`, category
  "testing") on the SM8250 SoC page; the kernel package is
  `linux-postmarketos-qcom-sm8250`.
- **Device tree exists**: `qcom/sm8250-retroidpocket-rp5.dts`
  (+ `sm8250-retroidpocket-common.dtsi`) in the swift-linux board
  definition. Boot is UEFI (`arm-efi`), chainloaded from the
  Qualcomm/Android bootloader to GRUB `bootaa64.efi`.
- **The swift-linux patch set** (29 patches: gamepad driver, both
  display panels, PM8150B regulators/charger, SPMI haptics, force
  feedback, RP5 backlight ramping, wifi/BT MAC fixup, boot fan speed,
  GPU OPP table, 32-bit input syscalls for box86, DPU display fixes)
  is wired up but **unverified on hardware** — swift-linux itself says
  "Not yet built on hardware" and lists display, audio routing,
  gamepad, charging, suspend/resume, wifi and Bluetooth as
  unconfirmed from that repo.
- **Retroid's claim**: official Linux support (Armbian / Batocera)
  with open kernel source. A Retroid/Batocera thread describes the
  Batocera support as unofficial — treat the claim as "vendor-open",
  not "vendor-tested".

## What Vyra has done (build 29)

- Device profile: `vyra-devices/retroid-pocket-5.json` — the full spec
  above + per-component mainline status + the porting plan, machine
  readable. `vyra-device-check.py check retroid-pocket-5` passes.
- Hardware matrix: a Retroid Pocket 5 row in `docs/HARDWARE_MATRIX.md`
  (Vyra status NOT TESTED; per-column notes cite the mainline
  evidence, not a Vyra boot).
- VYRA INPUT: the control layout + ROCKNIX hotkeys are recorded in the
  profile (`vyra_input`). The SDL gamecontrollerdb mapping is
  **UNVERIFIED and not written** — no evdev name / GUID / VID:PID for
  the RP5 gamepad is on record in Vyra, and a GUID must be captured
  from a booted RP5 (evtest / SDL2 gamepad tool), never fabricated.
- The Arena game center is the handheld-first shell (mood-board
  adaptive rule: Handheld = VYRA ARENA first). The build-29 Arena
  launcher is the foundation for it; the desktop Plasma shell is not
  a handheld UI.

## The porting plan (what a Vyra RP5 build actually needs)

1. **ARM64 build pipeline**: a second Containerfile arch
   (fedora-bootc:45 aarch64) + a GitHub Actions aarch64 job. The
   current workflow is amd64-only. The Quay pin rule applies per-arch.
2. **SM8250 kernel**: Fedora 45 aarch64 kernel + the RP5 device tree
   + the 29-patch set (or the postmarketOS SM8250 kernel). A stock
   Fedora kernel does not carry the RP5 panel/gamepad patches.
3. **Boot**: the OpenABL install path (backup ABL, flash OpenABL, pick
   the RP5 model) or UEFI chainload from the Android bootloader.
   The device must be unlocked first. Flashing a bootloader can brick
   the device — that is the owner's call, never automated.
4. **Firmware**: Adreno 650 + Wi-Fi/BT firmware blobs in the image
   (linux-firmware covers most; verify the exact blobs on hardware).
5. **Input**: capture the gamepad evdev identity on a booted RP5,
   write the SDL mapping + udev rules, verify every control (sticks,
   triggers, Home, volume keys).
6. **Arena handheld shell**: the Arena game center as the first shell
   on the handheld form factor.
7. **Hardware test on a real RP5**: display, GPU (GL + Vulkan),
   Wi-Fi, Bluetooth, audio, gamepad, rumble, fan, charging,
   suspend/resume — each recorded in `HARDWARE_MATRIX.md` before any
   certification claim.

## Sources (checked 2026-11-30)

- ROCKNIX device page: https://rocknix.org/devices/retroid/retroid-pocket-5/
- postmarketOS SM8250 wiki: https://wiki.nura.eco/wiki/Qualcomm_Snapdragon_865/865%2B/870_(SM8250)
- swift-linux RP5 board definition: https://github.com/millertechnologyperu/swift-linux/blob/HEAD/sdk/board/retroid-pocket-5/README.md
- Liliputing: https://liliputing.com/retroid-pocket-5-is-a-219-handheld-game-console-with-a-5-5-inch-display-snapdragon-865-and-android-or-linux-support/
- RetroDex: https://retrodex.org/handheld/retroid-pocket-5/
- NotebookCheck (Retroid Linux support claim): https://www.notebookcheck.net/Retroid-Pocket-5-to-shake-up-retro-gaming-handheld-market-by-combining-1080p-AMOLED-display-with-Qualcomm-Snapdragon-865-chipset-5-000-mAh-battery-and-Linux-support.884348.0.html
