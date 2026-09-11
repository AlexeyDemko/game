"""Runtime and asset gates for single-shape VFX, independent of the game world."""

from __future__ import annotations

import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch
import wave

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import Q_ARG, QMetaObject, QObject, QUrl, Qt
from PySide6.QtGui import QGuiApplication, QImage, QPainter
from PySide6.QtQuick import QQuickView
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtTest import QTest

from combat_lab.duel.bridge import DuelBridge
from combat_lab.duel import replay, schools
from combat_lab.duel.engine import duel, make_fighter
from combat_lab.duel.setup import Side, side_view
from combat_lab.duel.sprites import install_sprite_provider

ROOT = Path(__file__).resolve().parents[1]


class SingleShapeAssetTests(unittest.TestCase):
    def test_shapes_are_transparent_vectors_with_visible_pixels(self):
        for path in (ROOT / "assets/combat/vfx/shapes").glob("*.svg"):
            with self.subTest(asset=path.name):
                renderer = QSvgRenderer(str(path))
                self.assertTrue(renderer.isValid())
                image = QImage(256, 320, QImage.Format_ARGB32_Premultiplied)
                image.fill(Qt.transparent)
                painter = QPainter(image)
                renderer.render(painter)
                painter.end()
                self.assertEqual(image.pixelColor(0, 0).alpha(), 0)
                self.assertTrue(any(image.pixelColor(x, y).alpha() > 100
                                    for x in range(0, 256, 8) for y in range(0, 320, 8)))

    def test_backgrounds_are_real_distinct_landscape_assets(self):
        images = [QImage(str(ROOT / "assets/combat/backgrounds" / name))
                  for name in (row["file"] for row in replay.BACKGROUNDS if row["file"])]
        self.assertEqual(len(images), 4)
        for image in images:
            self.assertFalse(image.isNull())
            self.assertEqual((image.width(), image.height()), (1536, 1024))
        for index, image in enumerate(images):
            for other in images[index + 1:]:
                self.assertNotEqual(image, other)

    def test_audio_keeps_headroom_and_fades_to_zero(self):
        peaks = []
        for path in (ROOT / "assets/combat/audio/prototype").glob("*.wav"):
            with self.subTest(sound=path.name), wave.open(str(path), "rb") as stream:
                samples = struct.unpack("<" + "h" * stream.getnframes(), stream.readframes(stream.getnframes()))
                peak = max(abs(value) for value in samples) / 32767
                peaks.append(peak)
                self.assertLessEqual(peak, 0.681)
                self.assertEqual(samples[-1], 0)
        self.assertGreater(max(peaks) - min(peaks), 0.10)


class TechniqueRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.view = QQuickView()
        self.warnings = []
        self.view.engine().warnings.connect(lambda rows: self.warnings.extend(str(row) for row in rows))
        self.view.setResizeMode(QQuickView.SizeRootObjectToView)
        self.view.setSource(QUrl.fromLocalFile(str(ROOT / "duel/qml/TechniqueEffect.qml")))
        self.assertEqual(self.view.status(), QQuickView.Ready)
        self.view.resize(800, 480)
        self.view.show()
        self.effect = self.view.rootObject()
        QTest.qWait(35)

    def tearDown(self):
        self.invoke("cancel")
        self.view.close()
        self.view.deleteLater()
        self.app.processEvents()
        self.assertEqual(self.warnings, [])

    def invoke(self, name, *values):
        self.assertTrue(QMetaObject.invokeMethod(self.effect, name,
                        *(Q_ARG("QVariant", value) for value in values)))

    def play(self, kind="sword", direction=1, automatic=False):
        start, end = (100, 700) if direction == 1 else (700, 100)
        self.invoke("play", kind, start, end, 220, 160, direction, 1, automatic)

    def test_each_shape_can_be_sampled_and_cancelled_on_both_sides(self):
        for kind in ("sword", "fist", "lightning", *replay.MARTIAL_CAST_MS):
            for direction in (1, -1):
                self.play(kind, direction)
                self.invoke("seek", 0.50)
                self.assertTrue(self.effect.property("active"))
                x = self.effect.property("movingX")
                self.assertTrue(100 < x < 700)
                self.assertEqual(self.effect.property("direction"), direction)
                self.invoke("cancel")
                self.assertFalse(self.effect.property("active"))

    def test_each_martial_form_waits_for_recorded_hit_and_fades_after_it(self):
        for kind, cast_ms in replay.MARTIAL_CAST_MS.items():
            with self.subTest(kind=kind):
                self.play(kind)
                form = self.effect.findChild(QObject, "cultivationEffect")
                self.assertTrue(form.property("visible"))
                self.assertEqual(form.property("kind"), kind)
                QTest.qWait(cast_ms + 120)
                self.assertTrue(self.effect.property("active"))
                self.assertAlmostEqual(self.effect.property("progress"), 0.66, places=3)
                self.assertFalse(self.effect.property("contacted"))
                self.invoke("contact", 1, "dodge")
                self.assertTrue(form.property("missed"))
                QTest.qWait(430)
                self.assertFalse(self.effect.property("active"))

    def test_blood_lash_resolves_three_independent_hits_including_dodge(self):
        self.play("blood_lash")
        form = self.effect.findChild(QObject, "cultivationEffect")
        for at, outcome in enumerate(("dodge", "block", "hit"), 1):
            self.invoke("contact", at, outcome)
            self.assertEqual(form.property("pulse"), at)
            self.assertEqual(form.property("missed"), outcome == "dodge")
            self.assertTrue(self.effect.property("active"))
            QTest.qWait(380)
        self.assertFalse(self.effect.property("active"))

    def test_martial_effects_leave_the_small_lightning_canvas_idle(self):
        canvas = self.effect.findChild(QObject, "lightningTexture")
        before = canvas.property("paints")
        for kind in replay.MARTIAL_CAST_MS:
            self.play(kind)
            self.invoke("seek", 0.52)
            QTest.qWait(30)
            self.invoke("contact", 1, "hit")
        self.assertEqual(canvas.property("paints"), before)

    def test_live_projectile_waits_for_semantic_contact_then_expires(self):
        self.play()
        QTest.qWait(620)
        self.assertTrue(self.effect.property("active"))
        self.assertAlmostEqual(self.effect.property("progress"), 0.66, places=2)
        self.invoke("contact", 1, "hit")
        QTest.qWait(360)
        self.assertFalse(self.effect.property("active"))

    def test_single_projectiles_have_the_slower_replay_cast_time(self):
        self.assertEqual(self.effect.property("projectileCastMs"), replay.PROJECTILE_CAST_MS)
        for kind in ("sword", "fist"):
            self.play(kind)
            QTest.qWait(380)
            self.assertLess(self.effect.property("progress"), 0.66)
            self.assertGreater(self.effect.property("progress"), 0.25)
            self.invoke("cancel")

    def test_formation_has_three_staggered_paths_on_both_sides(self):
        for kind in ("triple_fist", "sword_fan"):
            for direction in (1, -1):
                self.play(kind, direction, True)
                self.invoke("seek", 0.40)
                formation = self.effect.findChild(QObject, "spiritFormation")
                by_name = {row.objectName(): row for row in formation.childItems()}
                rows = [by_name["formationProjectile" + str(i)] for i in range(3)]
                self.assertEqual(len({row.property("fromY") for row in rows}), 3)
                self.assertGreater(rows[0].property("progress"), rows[1].property("progress"))
                self.assertGreater(rows[1].property("progress"), rows[2].property("progress"))
                self.assertTrue(all(row.property("direction") == direction for row in rows))
                self.invoke("cancel")

    def test_live_formation_waits_for_each_recorded_contact_and_marks_misses(self):
        self.play("triple_fist")
        QTest.qWait(880)
        self.assertAlmostEqual(self.effect.property("progress"), 0.4884, places=3)
        self.assertEqual(self.effect.property("deliveredContacts"), 0)
        formation = self.effect.findChild(QObject, "spiritFormation")
        rows = {row.objectName(): row for row in formation.childItems()}
        self.invoke("contact", 1, "dodge")
        QTest.qWait(330)
        self.assertAlmostEqual(self.effect.property("progress"), 0.6184, places=3)
        self.assertEqual(self.effect.property("deliveredContacts"), 1)
        self.assertFalse(rows["formationProjectile0"].property("showImpact"))
        self.assertFalse(rows["formationProjectile1"].property("showImpact"))
        self.invoke("contact", 2, "block")
        self.assertTrue(rows["formationProjectile1"].property("showImpact"))
        self.invoke("contact", 3, "hit")
        QTest.qWait(500)
        self.assertFalse(self.effect.property("active"))

    def test_missed_single_projectile_has_no_hit_flash(self):
        self.play("fist")
        self.invoke("contact", 1, "dodge")
        self.assertTrue(self.effect.property("missed"))
        self.assertTrue(self.effect.property("contacted"))
        QTest.qWait(300)
        self.assertFalse(self.effect.property("active"))

    def test_live_bell_only_resolves_one_reply(self):
        contacts = []
        self.effect.previewContact.connect(contacts.append)
        self.play("bell", automatic=False)
        QTest.qWait(700)
        self.assertAlmostEqual(self.effect.property("progress"), 0.64, places=3)
        self.assertTrue(self.effect.property("active"))
        self.invoke("contact", 1, "block")
        QTest.qWait(500)
        self.assertFalse(self.effect.property("active"))
        self.assertEqual(contacts, [])

    def test_each_new_showcase_delivers_three_contacts_then_stops(self):
        contacts = []
        self.effect.previewContact.connect(contacts.append)
        for kind in ("triple_fist", "sword_fan", "bell"):
            contacts.clear()
            self.play(kind, automatic=True)
            QTest.qWait(2150)
            self.assertFalse(self.effect.property("active"))
            self.assertEqual(self.effect.property("deliveredContacts"), 3)
            self.assertEqual(len(contacts), 3)

    def test_switching_preview_cancels_pending_formation_contacts(self):
        contacts = []
        self.effect.previewContact.connect(contacts.append)
        self.play("bell", automatic=True)
        QTest.qWait(150)
        self.play("sword", automatic=True)
        QTest.qWait(1850)
        self.assertEqual(contacts, ["sword"])
        self.assertFalse(self.effect.property("active"))

    def test_lightning_is_bounded_and_does_not_repaint_at_frame_rate(self):
        self.play("lightning", automatic=True)
        canvas = self.effect.findChild(QObject, "lightningTexture")
        before = canvas.property("paints")
        QTest.qWait(800)
        self.assertFalse(self.effect.property("active"))
        self.assertLessEqual(canvas.property("paints") - before, 8)
        self.assertEqual(canvas.property("height"), 180)

    def test_preview_pause_does_not_advance_or_recalculate_the_fight(self):
        bridge = DuelBridge()
        bridge.start()
        record = bridge.record.copy()
        cursor = bridge.cursor
        bridge.pausePlayback()
        QTest.qWait(40)
        self.assertEqual(bridge.cursor, cursor)
        self.assertEqual(bridge.record, record)
        self.assertFalse(bridge.playing)

    def test_bridge_uses_the_same_cast_duration_at_each_pace(self):
        bridge = DuelBridge()
        for move_id in (*replay.TECHNIQUE_VISUALS, "block", "dodge"):
            for pace in (0.5, 1.0, 2.0):
                bridge._rows = [{"type": "move_start", "moveId": move_id}, {"type": "finish"}]
                bridge.cursor = -1
                bridge.playing = True
                bridge.pace = pace
                with patch.object(bridge, "_schedule") as schedule:
                    bridge._advance()
                schedule.assert_called_once_with(replay.duration_of("move_start", move_id) / pace)
        bridge.pausePlayback()

    def test_presets_invalidate_the_old_replay_and_order_skips_hidden_moves(self):
        bridge = DuelBridge()
        bridge.start()
        bridge.setPreset("left", "defense")
        self.assertFalse(bridge.playing)
        self.assertEqual(bridge.record, {})
        self.assertEqual(bridge.cursor, -1)
        side = bridge.sides["left"]
        before = side.loadout()
        hidden = next(m for m in side.order if m not in side.used)
        side.order.remove(hidden)
        side.order.insert(1, hidden)
        bridge.lowerMove("left", 0)
        self.assertEqual(side.loadout()[:2], before[1::-1])
        bridge.raiseMove("left", side.order.index(before[0]))
        self.assertEqual(side.loadout(), before)

    def test_each_hit_in_a_lightning_volley_gets_its_own_pulse(self):
        self.play("lightning")
        for pulse in range(1, 6):
            self.invoke("contact", pulse, "hit")
            self.assertEqual(self.effect.property("pulseIndex"), pulse)
            self.assertTrue(self.effect.property("active"))
        QTest.qWait(360)
        self.assertFalse(self.effect.property("active"))


class BarrierRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.view = QQuickView()
        self.warnings = []
        self.view.engine().warnings.connect(lambda rows: self.warnings.extend(str(row) for row in rows))
        self.view.setSource(QUrl.fromLocalFile(str(ROOT / "duel/qml/BarrierField.qml")))
        self.assertEqual(self.view.status(), QQuickView.Ready)
        self.view.resize(240, 300)
        self.view.setResizeMode(QQuickView.SizeRootObjectToView)
        self.view.show()
        self.field = self.view.rootObject()

    def tearDown(self):
        self.view.close()
        self.view.deleteLater()
        self.app.processEvents()
        self.assertEqual(self.warnings, [])

    def test_shield_persists_then_stacks_and_loses_strength(self):
        self.field.setProperty("shieldPoints", 14)
        QTest.qWait(1250)
        self.assertAlmostEqual(self.field.property("opacity"), 1)
        self.assertAlmostEqual(self.field.property("strength"), 0.5)
        self.assertTrue(self.field.property("visible"))
        self.field.setProperty("shieldPoints", 28)
        QTest.qWait(250)
        self.assertAlmostEqual(self.field.property("strength"), 1)
        self.assertTrue(self.field.property("gaining"))
        self.field.setProperty("shieldPoints", 7)
        QTest.qWait(250)
        self.assertAlmostEqual(self.field.property("strength"), 0.25)
        self.assertFalse(self.field.property("gaining"))

    def test_empty_pool_and_death_remove_the_shell(self):
        self.field.setProperty("shieldPoints", 14)
        QTest.qWait(300)
        self.field.setProperty("shieldPoints", 0)
        QTest.qWait(300)
        self.assertFalse(self.field.property("visible"))
        self.field.setProperty("shieldPoints", 14)
        QTest.qWait(300)
        self.field.setProperty("alive", False)
        QTest.qWait(300)
        self.assertFalse(self.field.property("visible"))


class ArenaShieldIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def test_replay_drives_hud_and_preview_never_leaks_into_real_guard(self):
        view = QQuickView()
        warnings = []
        view.engine().warnings.connect(lambda rows: warnings.extend(str(row) for row in rows))
        provider = install_sprite_provider(view.engine())
        view.setInitialProperties({"art": replay.as_dict(),
                                   "leftInfo": side_view("left", Side.fresh("qi")),
                                   "rightInfo": side_view("right", Side.fresh("body"))})
        view.setSource(QUrl.fromLocalFile(str(ROOT / "duel/qml/DuelArena.qml")))
        self.assertEqual(view.status(), QQuickView.Ready)
        arena = view.rootObject()
        view.setResizeMode(QQuickView.SizeRootObjectToView)
        view.resize(720, 600)
        view.show()
        record = duel(make_fighter("left", "Л", "qi", ("still_barrier",)),
                      make_fighter("right", "П", "body", ("iron_palm",)), "view-guard")

        def invoke(name, *values):
            self.assertTrue(QMetaObject.invokeMethod(arena, name,
                            *(Q_ARG("QVariant", value) for value in values)))

        try:
            invoke("resetFor", record)
            hud = arena.findChild(QObject, "leftFighterHud")
            shell = arena.findChild(QObject, "leftBarrier")
            # Intrinsic body defense is not displayed as a magical shield.
            self.assertEqual(arena.property("leftShieldPoints"), 0)
            for event in record["events"]:
                invoke("applyEvent", event)
                points = max(0, event["leftGuard"] - record["left"]["baseGuard"])
                self.assertAlmostEqual(arena.property("leftShieldPoints"), points)
                self.assertAlmostEqual(shell.property("shieldPoints"), points)
                self.assertAlmostEqual(hud.property("shieldPoints"), points)
                self.assertEqual(hud.property("hp"), event["leftHp"])
                if event["type"] == "guard":
                    # Stack a sample shield, drain it, then resume the same recorded event.
                    invoke("previewTechnique", "shield", "left")
                    invoke("adjustPreviewShield", "left", 14)
                    self.assertAlmostEqual(arena.property("leftShieldPoints"), points + 28)
                    invoke("adjustPreviewShield", "left", -7)
                    self.assertAlmostEqual(arena.property("leftShieldPoints"), points + 21)
                    invoke("applyEvent", event)
                    self.assertFalse(arena.property("previewActive"))
                    self.assertAlmostEqual(arena.property("leftShieldPoints"), points)
            invoke("clearPreviewShield")
            self.assertEqual(arena.property("leftShieldPoints"), 0)
            self.assertEqual(arena.property("rightShieldPoints"), 0)
        finally:
            arena.setProperty("clockRunning", False)
            view.close()
            view.deleteLater()
            self.app.processEvents()
            _ = provider
        self.assertEqual(warnings, [])


class DefenseArenaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def setUp(self):
        self.view = QQuickView()
        self.warnings = []
        self.view.engine().warnings.connect(lambda rows: self.warnings.extend(str(row) for row in rows))
        self.provider = install_sprite_provider(self.view.engine())
        self.view.setInitialProperties({"art": replay.as_dict(),
                                       "leftInfo": side_view("left", Side.fresh("body")),
                                       "rightInfo": side_view("right", Side.fresh("qi"))})
        self.view.setSource(QUrl.fromLocalFile(str(ROOT / "duel/qml/DuelArena.qml")))
        self.assertEqual(self.view.status(), QQuickView.Ready)
        self.view.setResizeMode(QQuickView.SizeRootObjectToView)
        self.view.resize(780, 620)
        self.view.show()
        self.arena = self.view.rootObject()

    def tearDown(self):
        self.arena.setProperty("clockRunning", False)
        self.view.close()
        self.view.deleteLater()
        self.app.processEvents()
        self.assertEqual(self.warnings, [])

    def invoke(self, name, *values):
        self.assertTrue(QMetaObject.invokeMethod(self.arena, name,
                        *(Q_ARG("QVariant", value) for value in values)))

    def item(self, name):
        # QQuick repeater instances are visual children, not always QObject children.
        def find(item):
            if item.objectName() == name:
                return item
            for child in item.childItems():
                result = find(child)
                if result is not None:
                    return result
            return None
        result = find(self.arena)
        self.assertIsNotNone(result, name)
        return result

    def test_every_existing_martial_move_uses_its_native_visual_in_real_records(self):
        for move in schools.MOVES:
            visual = replay.TECHNIQUE_VISUALS[move.definition_id]
            if visual not in replay.MARTIAL_CAST_MS:
                continue
            for actor in ("left", "right"):
                with self.subTest(move=move.definition_id, actor=actor):
                    other = "right" if actor == "left" else "left"
                    attacker = make_fighter(actor, "А", move.school_id, (move.definition_id,), resource_bonus=80)
                    defender = make_fighter(other, "Б", "body", ())
                    defender.hp = 40  # Finisher eligibility, not a different move definition.
                    fighters = {actor: attacker, other: defender}
                    record = duel(fighters["left"], fighters["right"], "native-vfx")
                    self.invoke("resetFor", record)
                    started = hit = False
                    for event in record["events"]:
                        self.invoke("applyEvent", event)
                        effect = self.item("techniqueEffect")
                        if event["type"] == "move_start" and event["moveId"] == move.definition_id:
                            started = True
                            self.assertEqual(effect.property("kind"), visual)
                            self.assertEqual(effect.property("direction"), 1 if actor == "left" else -1)
                            self.assertTrue(effect.property("active"))
                            self.assertFalse(effect.property("autoContact"))
                            legacy = self.arena.property("effects").toVariant()
                            self.assertFalse(any(row["kind"] in {"cast_visual", "technique_sign"} for row in legacy))
                        if event["type"] == "hit" and event.get("moveId") == move.definition_id:
                            self.assertTrue(effect.property("contacted"))
                            hit = True
                            break
                    self.assertTrue(started and hit)

    def test_stranger_stays_on_the_ground_in_all_six_poses(self):
        record = duel(make_fighter("left", "Л", "body"), make_fighter("right", "П", "qi"), "feet")
        self.invoke("resetFor", record)
        self.arena.setProperty("rightOpponentKind", "stranger")
        sprite = self.item("rightShadowOpponent")
        for pose, frame in zip(("idle", "step", "palm", "heavy", "hurt", "down"), self.provider.opponent_frames["stranger"]):
            with self.subTest(pose=pose):
                self.arena.setProperty("rightVisualPose", pose)
                self.app.processEvents()
                bottom = next(y for y in range(511, -1, -1) if any(frame.pixelColor(x, y).alpha() > 32 for x in range(512)))
                foot_y = sprite.y() + sprite.height() * (bottom + 1) / 512
                self.assertAlmostEqual(foot_y, self.arena.property("ground"), delta=0.1)
                self.assertTrue(sprite.property("visible"))

    def test_school_auras_have_three_distinct_motifs_and_vanish_on_defeat(self):
        expected = {
            "body": ("ground", "bodyAuraGround"),
            "qi": ("orbit", "qiAuraOrbit"),
            "blood": ("flow", "bloodAuraFlow"),
        }
        for school_id, (motif, visible_name) in expected.items():
            with self.subTest(school=school_id):
                record = duel(make_fighter("left", "Л", school_id),
                              make_fighter("right", "П", "body"), "aura-" + school_id)
                self.invoke("resetFor", record)
                aura = self.item("leftSchoolAura")
                self.app.processEvents()
                self.assertEqual(aura.property("school"), school_id)
                self.assertEqual(aura.property("motif"), motif)
                self.assertTrue(aura.property("visible"))
                visible = {name: self.item(name).property("visible")
                           for name in ("bodyAuraGround", "qiAuraOrbit", "bloodAuraFlow")}
                self.assertEqual([name for name, shown in visible.items() if shown], [visible_name])

        record = duel(make_fighter("left", "Л", "qi"),
                      make_fighter("right", "П", "blood"), "aura-down")
        self.invoke("resetFor", record)
        for event in record["events"]:
            self.invoke("applyEvent", event)
            if event["type"] == "down":
                side = event["actor"]
                self.assertFalse(self.item(side + "SchoolAura").property("visible"))
                break
        else:
            self.fail("defeat event missing")

    def test_school_aura_uses_no_canvas_or_private_animation_timer(self):
        source = (ROOT / "duel/qml/SchoolAura.qml").read_text(encoding="utf-8")
        self.assertNotIn("Canvas {", source)
        self.assertNotIn("Timer {", source)

    def test_block_and_dodge_move_existing_sprites_and_publish_real_charges(self):
        for mode in ("block", "dodge"):
            for shape in ("shadow", "beast", "fighter", "stranger"):
                with self.subTest(mode=mode, shape=shape):
                    self.arena.setProperty("rightOpponentKind", shape)
                    record = duel(make_fighter("left", "Л", "body", ("iron_palm",)),
                                  make_fighter("right", "П", "qi", (mode,)), "defense-pose")
                    self.invoke("resetFor", record)
                    for event in record["events"]:
                        self.invoke("applyEvent", event)
                        if event["type"] == mode:
                            break
                    else:
                        self.fail("defensive event missing")
                    reaction = self.item("rightDefenseReaction")
                    self.assertTrue(reaction.property("visible"))
                    self.assertEqual(reaction.property("kind"), mode + "Hit")
                    self.assertGreater(reaction.property("amount"), 0)
                    hud = self.item("rightFighterHud")
                    self.assertEqual(hud.property("defenseCharges"), event["rightDefenseCharges"])
                    self.assertEqual(hud.property("hp"), event["rightHp"])
                    QTest.qWait(160)
                    sprite = self.item("rightPrototypeSprite" if shape == "fighter" else "rightShadowOpponent")
                    self.assertEqual(sprite.property("pose"), "step")
                    self.assertGreater(abs(sprite.property("rotation")), 0.1)
                    self.assertGreater(self.arena.property("rightVisualOffset"), 0)
                    if mode == "dodge":
                        self.assertEqual(event["rightHp"], record["right"]["maxHp"])
                        self.assertEqual(self.arena.property("impactFlash"), 0)
                    QTest.qWait(520)
                    self.assertFalse(reaction.property("visible"))

    def test_left_defense_uses_the_mirrored_motion(self):
        record = duel(make_fighter("left", "Л", "body", ("dodge",)),
                      make_fighter("right", "П", "qi", ("jade_needle",)), "left-dodge")
        self.invoke("resetFor", record)
        for event in record["events"]:
            self.invoke("applyEvent", event)
            if event["type"] == "dodge":
                break
        reaction = self.item("leftDefenseReaction")
        self.assertTrue(reaction.property("visible"))
        QTest.qWait(150)
        self.assertLess(self.arena.property("leftVisualOffset"), 0)
        self.assertLess(self.item("leftPrototypeSprite").property("rotation"), 0)

    def test_bell_is_held_until_its_recorded_reply_and_not_an_automatic_attack(self):
        left, right = Side.fresh("body"), Side.fresh("qi")
        left.preset("defense")
        right.preset("pressure")
        record = duel(make_fighter("left", "Л", "body", left.loadout()),
                      make_fighter("right", "П", "qi", right.loadout()), "bell-view")
        self.invoke("resetFor", record)
        bell = self.item("leftPreparedBell")
        seen_cast = seen_reply = False
        for event in record["events"]:
            self.invoke("applyEvent", event)
            if event["type"] == "guard" and event.get("moveId") == "spirit_bell":
                seen_cast = True
                self.assertTrue(bell.property("visible"))
                self.assertEqual(bell.property("waveCount"), 0)
            if event["type"] == "counter_start":
                seen_reply = True
                self.assertFalse(bell.property("visible"))
                effect = self.item("techniqueEffect")
                self.assertEqual(effect.property("kind"), "bell")
                self.assertTrue(effect.property("active"))
                self.assertFalse(effect.property("autoContact"))
                break
        self.assertTrue(seen_cast and seen_reply)

    def test_early_knockout_cancels_unresolved_formation_projectiles(self):
        target = make_fighter("right", "П", "body", ())
        target.hp = 1
        record = duel(make_fighter("left", "Л", "qi", ("sword_fan",)), target, "early-ko")
        self.invoke("resetFor", record)
        for event in record["events"]:
            self.invoke("applyEvent", event)
            if event["type"] == "move_end" and event.get("moveId") == "sword_fan":
                self.assertEqual(event["resolved"], 1)
                self.assertFalse(self.item("techniqueEffect").property("active"))
                break


class LoadoutWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication([])

    def test_new_scenes_and_stranger_cycle_before_and_during_a_fight(self):
        engine = QQmlApplicationEngine()
        bridge = DuelBridge()
        warnings = []
        engine.warnings.connect(lambda rows: warnings.extend(str(row) for row in rows))
        provider = install_sprite_provider(engine)
        engine.rootContext().setContextProperty("duelBridge", bridge)
        engine.setInitialProperties({"soundEnabled": False})
        engine.load(QUrl.fromLocalFile(str(ROOT / "duel/qml/DuelLabWindow.qml")))
        self.assertTrue(engine.rootObjects())
        window = engine.rootObjects()[0]
        try:
            for live in (False, True):
                if live:
                    bridge.start()
                    bridge.pausePlayback()
                before = bridge.record.copy()
                for property_name, method, rows in (("opponentKind", "cycleOpponent", replay.OPPONENT_APPEARANCES),
                                                     ("backgroundKind", "cycleBackground", replay.BACKGROUNDS)):
                    seen = set()
                    for _ in rows:
                        selected = window.property(property_name)
                        seen.add(selected)
                        if property_name == "opponentKind":
                            card = window.findChild(QObject, "rightFighterSetup")
                            expected = "" if selected == "fighter" else next(row["name"] for row in rows if row["id"] == selected)
                            self.assertEqual(card.property("fixedAppearance"), expected)
                        else:
                            scene = next(row for row in rows if row["id"] == selected)
                            source = window.findChild(QObject, "arenaBackground").property("source").toString()
                            self.assertTrue(source.endswith(scene["file"]) if scene["file"] else not source)
                        self.assertTrue(QMetaObject.invokeMethod(window, method))
                        self.app.processEvents()
                    self.assertEqual(seen, {row["id"] for row in rows})
                self.assertEqual(bridge.record, before)
                self.assertFalse(bridge.playing)
        finally:
            bridge.pausePlayback()
            window.close()
            engine.deleteLater()
            self.app.processEvents()
            _ = provider
        self.assertEqual(warnings, [])

    def test_preset_tabs_and_toggle_signals_edit_the_actual_build_and_clear_old_results(self):
        engine = QQmlApplicationEngine()
        bridge = DuelBridge()
        warnings = []
        engine.warnings.connect(lambda rows: warnings.extend(str(row) for row in rows))
        provider = install_sprite_provider(engine)
        engine.rootContext().setContextProperty("duelBridge", bridge)
        engine.setInitialProperties({"soundEnabled": False})
        engine.load(QUrl.fromLocalFile(str(ROOT / "duel/qml/DuelLabWindow.qml")))
        self.assertTrue(engine.rootObjects())
        window = engine.rootObjects()[0]
        try:
            bridge.start()
            bridge.runBatch(2)
            card = window.findChild(QObject, "leftFighterSetup")
            self.assertTrue(QMetaObject.invokeMethod(card, "presetPicked", Q_ARG(str, "defense")))
            QTest.qWait(40)
            self.assertEqual(bridge.sides["left"].loadout()[0], "spirit_bell")
            self.assertEqual(bridge.record, {})
            self.assertEqual(bridge.batch, {})
            self.assertFalse(bridge.playing)
            def rows():
                value = card.property("visibleMoves")
                return value.toVariant() if hasattr(value, "toVariant") else value
            self.assertEqual([r["id"] for r in rows()], list(bridge.sides["left"].loadout()))
            removed = rows()[0]["index"]
            self.assertTrue(QMetaObject.invokeMethod(card, "moveToggled", Q_ARG(int, removed)))
            card.setProperty("showAvailable", True)
            available = rows()
            self.assertTrue(all(not r["used"] for r in available))
            dodge = next(r for r in available if r["id"] == "dodge")
            self.assertTrue(QMetaObject.invokeMethod(card, "moveToggled", Q_ARG(int, dodge["index"])))
            self.assertIn("dodge", bridge.sides["left"].loadout())
            self.assertEqual(len(bridge.sides["left"].loadout()), 4)
            self.assertEqual(window.findChild(QObject, "leftFighterHud").property("hp"), 128)
            right = window.findChild(QObject, "rightFighterSetup")
            self.assertTrue(QMetaObject.invokeMethod(right, "presetPicked", Q_ARG(str, "defense")))
            self.assertIn("dodge", bridge.sides["right"].loadout())
            for mode in ("block", "dodge"):
                record = duel(make_fighter("left", "Л", "body", ("iron_palm",)),
                              make_fighter("right", "П", "blood", (mode,)), "ribbon-reaction")
                bridge.fightStarted.emit(record)
                # A stored charge may trigger after the defender's own offensive turn.
                window.setProperty("rightMoveId", "red_claw")
                event = next(e for e in record["events"] if e["type"] == mode)
                bridge.eventFired.emit(event)
                self.assertEqual(window.property("rightMoveId"), mode)
        finally:
            bridge.pausePlayback()
            window.close()
            engine.deleteLater()
            self.app.processEvents()
            _ = provider
        self.assertEqual(warnings, [])


if __name__ == "__main__":
    unittest.main()
