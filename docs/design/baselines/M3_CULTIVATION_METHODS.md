# M3 Baseline — Three Real Cultivation Methods

Status: complete on 14 August 2026.

## Reproducible evidence

Run from `heavenly_flow/`:

```powershell
python -m unittest tests.test_m3_cultivation -v
python -m tools.m3_report
python -m unittest discover -s tests -v
```

The QML smoke check loads `ui/qml/Main.qml` offscreen with a real initialized `GameEngine` and `GameBridge`; the milestone screenshot is generated at `.artifacts/m3-cultivation-method.png` and is intentionally ignored by Git.

## Delivered contracts

- Shared persistent cultivation anatomy: five vessel parts, meridian topology/opened/blocked/strain state, foundation stability/purity/coherence/grade, Qi pressure, fatigue, conditions and deviations.
- One atomic session protocol: authored action + focus + 2/4/8/12 hours → exact preview → optional pause/warning → continue/reduce/stop → time and state resolution.
- Three different state machines:
  - Fragmented Five Phases: five reservoirs, generation, suppression, impurity, imbalance and place proofs.
  - Faded Yin–Yang: two poles, active polarity, transition contexts, turbulence and paired proofs.
  - Tarnished Precious Body: five tempered parts, stress, damage, heat, quench, material proof and recovery debt.
- 24 authored irreversible nodes (8 per method), 73 mutually exclusive options and 9 explicit flaw/mastery/evolution definitions. Every selected option produces a machine-readable command/rule/eligibility/consequence contract and cross-system connections; there are zero pure percentage nodes.
- Hard method thresholds are executable rules: elemental imbalance can block generation; turbulence can burn/block a meridian; organ damage caps session length; torn sinew disables Sinew Load; body stress at 100 becomes damage and a named scar.
- 15 authored vertical-slice combat forms with roles, typed effect modules, visible tells, counters and produced/consumed chain tags. Stance policy supports Method Flow, Balanced, Guarded and Aggressive behavior.
- Prepared Body Refinement 9 → Qi Condensation dossier uses method-specific exact predicates. Preview and resolver share the same predicates; failure preserves progress and adds recovery state; success is monotonic across attack, defense, speed, body and soul budgets.
- QML presents cultivation anatomy, living method resources, session planner, explained risk rules, warning choices, breakthrough dossier, all node comparisons and combat stance policy.

## Acceptance numbers

`python -m tools.m3_report` currently proves:

- methods: 3;
- nodes: 24 (8 each);
- behavioral options: 73 / 73;
- connected options: 73 / 73;
- flaw/mastery/evolution definitions: 9;
- pure percentage nodes: 0;
- authored combat techniques with effects/tells/counters/chains: 15 / 15;
- minimum pairwise trace divergence: 0.8696 (required ≥0.45);
- prepared Body→Qi routes without stat regression: 3 / 3.

## Milestone boundary

M3 exposes route, schedule, social, combat and future story/economy hooks, but does not fabricate the systems that consume all of them. Producer ownership and finite stock belong to M4; NPC obligations and purposeful schedules belong to M5; authored story consequences and sect doctrine belong to M7. The method contracts are stable inputs for those milestones.
