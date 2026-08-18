# Quiet Cultivation Companion

Implemented as a deliberately small alternative mode while the main campaign concept is under review. It is launched from the same executable but does not initialize `GameEngine` and cannot mutate a campaign save.

## Contract

- Real wall-clock progression, including time passed while the application was closed.
- No speed controls, combat, death, resources or monetized idle-game loops.
- 36 automatic minor stages: 9 Body Refinement, 9 Qi Condensation, 9 Foundation Establishment and 9 Golden Core.
- One minor stage takes 2/3/5/8 real hours by realm.
- A small deterministic setback may move the current bar back; a completed stage never regresses.
- A bounded Russian meditation journal receives a record every 20 minutes plus breakthrough records.
- In-window and native tray breakthrough notifications.
- Separate atomic JSON state under the application data directory.

## Visual assets

The three character scenes are project assets under `heavenly_flow/ui/assets/companion/`. They use one identity anchor and progress from patched novice robes through a mountain Foundation pavilion to a Golden Core terrace. ImageGen was used in built-in mode with `stylized-concept` / `identity-preserve` prompts; no text or UI is baked into the images.

## Verification

- `python -m unittest tests.test_quiet_cultivation -q`
- offscreen load of `ui/qml/CompanionWindow.qml` with a real `CompanionBridge`
- visual offscreen render at 452×720
