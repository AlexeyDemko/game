# Single-shape technique effects

These SVGs are authored project-native vector assets, not generated frame sheets.
Sword, fist and shield each use one static shape. Radial/linear gradients provide
cached soft light without an offscreen blur shader or Canvas shadowBlur.
The QML component animates translation, scale and opacity. Lightning is the only
Canvas: a narrow 180px-high strip with four deterministic branching geometries.

`TechniqueEffect.qml` consumes these assets for both live replay and isolated
previews. Contact is triggered by the replay's hit event, not a second guessed
animation clock. The old Jade Needle atlas stays in the repository as a comparison
asset, but is not instantiated by the arena.
