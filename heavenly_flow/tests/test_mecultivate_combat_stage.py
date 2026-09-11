"""COMBAT-I4: the production replay scene and its self-contained art pack."""

from __future__ import annotations

from pathlib import Path
import unittest

from core.mecultivate.definitions import combat_forms


PROJECT_ROOT = Path(__file__).resolve().parents[1]
QML_ROOT = PROJECT_ROOT / "ui" / "qml" / "mecultivate"
STAGE = QML_ROOT / "combat" / "CombatStage.qml"
ASSET_ROOT = PROJECT_ROOT / "ui" / "assets" / "mecultivate" / "combat"


class ProductionCombatStageTests(unittest.TestCase):
    def test_stage_is_a_presentation_consumer_not_a_second_resolver(self):
        source = STAGE.read_text(encoding="utf-8")

        self.assertIn("onEventSerialChanged: applyEvent(event)", source)
        self.assertIn("syncSnapshot(row)", source)
        self.assertNotIn("mecultivateBridge", source)
        self.assertNotIn("combat_resolver", source)
        self.assertNotIn("combat_lab", source)

    def test_all_fifteen_forms_have_a_production_visual_mapping(self):
        source = STAGE.read_text(encoding="utf-8")

        self.assertEqual(15, len(combat_forms.MOVES))
        for form in combat_forms.MOVES:
            with self.subTest(form=form.definition_id):
                self.assertIn(f'"{form.definition_id}"', source)
                self.assertIn(f'"{form.vfx}"', source)

    def test_three_schools_four_appearances_and_five_backgrounds_are_packaged(self):
        aura = (QML_ROOT / "combat" / "SchoolAura.qml").read_text(encoding="utf-8")
        for school in ("body", "qi", "blood"):
            self.assertIn(f'"{school}"', aura)

        for appearance in ("hero", "shadow", "beast", "stranger"):
            frames = sorted((ASSET_ROOT / "fighters" / appearance).glob("*.png"))
            self.assertEqual(6, len(frames), appearance)
        self.assertEqual(6, len(list((ASSET_ROOT / "fighters" / "hero-palm").glob("*.png"))))

        backgrounds = sorted((ASSET_ROOT / "backgrounds").glob("*.png"))
        self.assertEqual(4, len(backgrounds))
        self.assertIn('backgroundKind === "paper"', STAGE.read_text(encoding="utf-8"))

    def test_reactions_persistent_barrier_and_soft_sound_bank_ship_with_stage(self):
        stage = STAGE.read_text(encoding="utf-8")
        overlay = (QML_ROOT / "CombatOverlay.qml").read_text(encoding="utf-8")
        sound = (QML_ROOT / "combat" / "CombatSoundBank.qml").read_text(encoding="utf-8")

        self.assertIn('pulseReaction(target, "blockHit")', stage)
        self.assertIn('pulseReaction(target, "dodgeHit")', stage)
        self.assertIn("leftBarrierActive", stage)
        self.assertIn("masterVolume: 0.20", sound)
        self.assertGreaterEqual(len(list((ASSET_ROOT / "audio" / "prototype").glob("*.wav"))), 12)
        for control in ("replayPaused", "replaySpeed", "completeReplay"):
            self.assertIn(control, overlay)


if __name__ == "__main__":
    unittest.main()
