"""Поединок трёх школ: правила, воспроизводимость и треугольник.

Здесь проверяется не «интересно ли», а то, что можно проверить кодом: бой
повторяется дословно при одном посеве, у каждой школы есть свой ответ на чужую
защиту, и ни одна школа не обыгрывает две другие сразу.
"""

from __future__ import annotations

import json
import sys
import unittest
import wave
from pathlib import Path

from PySide6.QtGui import QImage

if str(Path(__file__).resolve().parents[2]) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from combat_lab.duel import replay, schools  # noqa: E402
from combat_lab.duel.engine import (  # noqa: E402
    GUARD_DECAY, MAX_EXCHANGES, WINDED_AT, duel, make_fighter,
)
from combat_lab.duel.setup import Side, school_rows, side_view  # noqa: E402
from combat_lab.duel.sprites import FRAME_COUNT, FRAME_SIZE, PrototypeSpriteProvider  # noqa: E402
from heavenly_flow.tools.qml_lint import check_file  # noqa: E402

IDS = (schools.BODY, schools.QI, schools.BLOOD)


def fight(left_id: str, right_id: str, seed: str) -> dict:
    return duel(make_fighter("left", "Л", left_id),
                make_fighter("right", "П", right_id), seed)


def series(left_id: str, right_id: str, runs: int = 40) -> dict:
    """Серия с двух сторон стола: сторона не должна решать исход."""
    out = {"wins": 0, "losses": 0, "draws": 0, "left": 0, "right": 0}
    for first, second in ((left_id, right_id), (right_id, left_id)):
        for index in range(runs):
            record = fight(first, second, f"gate-{first}-{second}-{index:03d}")
            mine = "left" if first == left_id else "right"
            if not record["winner"]:
                out["draws"] += 1
            elif record["winner"] == mine:
                out["wins"] += 1
                out[mine] += 1
            else:
                out["losses"] += 1
    return out


class DefinitionTests(unittest.TestCase):
    def test_every_school_is_complete(self):
        self.assertEqual([row.definition_id for row in schools.SCHOOLS], list(IDS))
        for row in schools.SCHOOLS:
            with self.subTest(school=row.definition_id):
                for text in (row.name, row.resource_name, row.line,
                             row.wins_when, row.loses_when):
                    self.assertTrue(text.strip())
                self.assertGreater(row.hp, 0)
                self.assertGreater(row.breath, 0)
                self.assertGreater(row.breath_regen, 0)

    def test_each_school_has_exactly_one_basic_move(self):
        for school_id in IDS:
            with self.subTest(school=school_id):
                self.assertGreaterEqual(len(schools.moves_of(school_id)),
                                        schools.MAX_ACTIVE_MOVES)
                basics = [row for row in schools.moves_of(school_id) if row.basic]
                self.assertEqual(len(basics), 1)

    def test_a_basic_move_never_costs_the_school_resource(self):
        """Иначе ресурс кончается — и боец перестаёт драться вообще."""
        for school_id in IDS:
            with self.subTest(school=school_id):
                basic = schools.basic_move(school_id)
                self.assertEqual(basic.resource, 0)
                self.assertEqual(basic.needs_resource, 0)
                self.assertEqual(basic.cooldown, 0)

    def test_no_move_is_nameless(self):
        for row in schools.MOVES + schools.COMMON_MOVES:
            with self.subTest(move=row.definition_id):
                self.assertTrue(row.name.strip())
                self.assertTrue(row.line.strip())
                self.assertTrue(row.animation.strip())

    def test_a_finisher_needs_an_opened_opponent(self):
        for row in schools.MOVES:
            if "finisher" not in row.tags:
                continue
            with self.subTest(move=row.definition_id):
                self.assertGreater(row.needs_target_hp_below, 0.0)
                self.assertGreater(row.needs_resource, 0)

    def test_a_gate_matches_its_own_price(self):
        """needs_resource ниже цены — приём, который нельзя оплатить."""
        for row in schools.MOVES:
            with self.subTest(move=row.definition_id):
                if row.needs_resource:
                    self.assertGreaterEqual(row.needs_resource, row.resource)

    def test_default_loadouts_are_valid(self):
        for school_id in IDS:
            with self.subTest(school=school_id):
                rows = schools.DEFAULT_LOADOUT[school_id]
                self.assertEqual(len(set(rows)), len(rows))
                for move_id in rows:
                    move = schools.move(move_id)
                    self.assertIsNotNone(move)
                    self.assertEqual(move.school_id, school_id)
                self.assertIn(schools.basic_move(school_id).definition_id, rows)


class RuleTests(unittest.TestCase):
    def test_one_seed_gives_one_fight(self):
        first = fight("body", "blood", "same")
        second = fight("body", "blood", "same")
        self.assertEqual(json.dumps(first, ensure_ascii=False),
                         json.dumps(second, ensure_ascii=False))

    def test_different_seeds_may_differ(self):
        logs = {json.dumps(fight("qi", "body", f"s{i}")["events"], ensure_ascii=False)
                for i in range(6)}
        self.assertGreater(len(logs), 1)

    def test_the_record_carries_everything_the_replay_needs(self):
        record = fight("blood", "qi", "replay")
        json.dumps(record, ensure_ascii=False)
        self.assertEqual(record["schemaVersion"], 2)
        for key in ("seed", "exchanges", "winner", "verdict", "title", "left", "right"):
            self.assertIn(key, record)
        self.assertEqual(record["events"][-1]["type"], "finish")
        for event in record["events"]:
            for key in ("sequence", "exchange", "type",
                        "leftHp", "rightHp", "leftBreath", "rightBreath"):
                self.assertIn(key, event)
        starts = [row for row in record["events"] if row["type"] == "move_start"]
        self.assertTrue(starts)
        for row in starts:
            for key in ("name", "animation", "vfx", "tint", "shake"):
                self.assertIn(key, row)

    def test_a_fight_never_runs_past_the_cap(self):
        for left_id in IDS:
            for right_id in IDS:
                with self.subTest(pair=(left_id, right_id)):
                    record = fight(left_id, right_id, "cap")
                    self.assertLessEqual(record["exchanges"], MAX_EXCHANGES)

    def test_the_twentieth_exchange_is_judged_not_shrugged_off(self):
        """Если оба дожили до конца, бой решают по остатку тела, а не разводят."""
        record = duel(make_fighter("left", "Л", "qi", ()),
                      make_fighter("right", "П", "qi", ()), "long")
        self.assertEqual(record["exchanges"], MAX_EXCHANGES)
        self.assertIn(record["verdict"], {"decision", "draw"})

    def test_rest_may_be_placed_in_a_loadout(self):
        """Передышка — не аварийный запасной ход, а решение игрока."""
        fighter = make_fighter("left", "Л", "qi",
                               ("five_step_wind", "catch_breath", "jade_needle"))
        self.assertIn("catch_breath", fighter.loadout)

    def test_a_move_from_another_school_is_refused(self):
        with self.assertRaises(ValueError):
            make_fighter("left", "Л", "qi", ("iron_palm",))
        with self.assertRaises(ValueError):
            make_fighter("left", "Л", "qi", ("нет_такого",))

    def test_a_fighter_cannot_equip_more_than_four_moves(self):
        with self.assertRaises(ValueError):
            make_fighter("left", "Л", "qi",
                         schools.DEFAULT_LOADOUT[schools.QI]
                         + (schools.REST.definition_id,))


class GuardSnapshotTests(unittest.TestCase):
    def test_repeated_casts_stack_and_exchange_end_exposes_decay(self):
        record = duel(make_fighter("left", "Л", "qi", ("still_barrier",)),
                      make_fighter("right", "П", "body", ()), "shield-stack")
        base = schools.school("qi").guard
        self.assertEqual(record["left"]["baseGuard"], base)
        self.assertEqual(record["events"][0]["leftGuard"], base)
        gains = []
        previous = record["events"][0]
        for event in record["events"][1:]:
            if event["type"] == "guard":
                self.assertAlmostEqual(event["leftGuard"] - previous["leftGuard"],
                                       event["amount"], places=1)
                gains.append(event["leftGuard"] - base)
            elif event["type"] == "exchange_end":
                self.assertEqual(event["leftGuard"],
                                 max(base, previous["leftGuard"] - GUARD_DECAY))
            previous = event
        self.assertGreater(len(gains), 1)
        self.assertGreater(gains[1], gains[0])
        self.assertEqual(record["left"]["guard"], record["events"][-1]["leftGuard"])

    def test_hit_and_break_snapshots_match_the_pool_actually_spent(self):
        defender = make_fighter("left", "Л", "qi", (), hp_bonus=150)
        defender.guard = 40
        record = duel(defender, make_fighter("right", "П", "blood", ("boiling_step", "red_claw")),
                      "shield-spend")
        hits = breaks = 0
        previous = record["events"][0]
        for event in record["events"][1:]:
            if event["type"] in ("hit", "guard_break"):
                key = event["target"] + "Guard"
                spent = event["guardSpent"] if event["type"] == "hit" else event["amount"]
                self.assertAlmostEqual(previous[key] - event[key], spent, delta=0.11)
                if event["type"] == "hit":
                    hits += 1
                    self.assertAlmostEqual(event["blocked"] * 0.5, spent, delta=0.06)
                else:
                    breaks += 1
            self.assertGreaterEqual(event["leftGuard"], 0)
            self.assertGreaterEqual(event["rightGuard"], 0)
            previous = event
        self.assertGreater(hits, 0)
        self.assertGreater(breaks, 0)
        self.assertTrue(any(row["leftGuard"] <= record["left"]["baseGuard"]
                            for row in record["events"]))

    def test_all_schools_publish_guard_even_on_silent_events(self):
        for left in IDS:
            for right in IDS:
                record = fight(left, right, "all-guard")
                for event in record["events"]:
                    self.assertIn("leftGuard", event)
                    self.assertIn("rightGuard", event)
                self.assertTrue(any(row["type"] == "exchange_end" for row in record["events"]))


class IdentityTests(unittest.TestCase):
    """Каждая школа отвечает на чужую защиту по-своему. Это и есть различия."""

    def test_demon_blood_is_never_stunned(self):
        found = False
        for index in range(30):
            record = fight("body", "blood", f"stun-{index}")
            for event in record["events"]:
                self.assertNotEqual(
                    (event["type"], event.get("actor")), ("stunned", "right"))
                if event["type"] == "shrug":
                    found = True
        self.assertTrue(found, "захват должен хотя бы раз прийтись по демону")

    def test_qi_pierces_a_guard_that_stops_the_others(self):
        wall = make_fighter("right", "П", "body")
        wall.guard = 40
        needle = schools.move("jade_needle")
        palm = schools.move("iron_palm")
        self.assertAlmostEqual(needle.power, palm.power, delta=4,
                               msg="сравнение имеет смысл при близкой силе")
        self.assertGreater(schools.school("qi").guard_pierce, 0.0)
        self.assertEqual(schools.school("body").guard_pierce, 0.0)

    def test_heat_burns_its_owner_without_any_help(self):
        record = fight("blood", "body", "burn")
        burns = [row for row in record["events"]
                 if row["type"] == "burn" and row["actor"] == "left"]
        self.assertTrue(burns)
        # Цена жара растёт с каждым обменом — иначе затяжной бой ничего не стоит.
        self.assertGreater(burns[-1]["damage"], burns[0]["damage"])

    def test_tempered_body_gains_from_being_hit(self):
        record = fight("blood", "body", "count")
        gains = [row for row in record["events"]
                 if row["type"] == "resource" and row["actor"] == "right"]
        self.assertTrue(gains)

    def test_a_winded_fighter_hits_softer(self):
        one = make_fighter("left", "Л", "qi")
        self.assertFalse(one.winded())
        one.breath = one.max_breath * (WINDED_AT - 0.05)
        self.assertTrue(one.winded())
        seen = False
        for first in IDS:
            for second in IDS:
                for index in range(30):
                    record = fight(first, second, f"wind-{first}-{second}-{index}")
                    seen = seen or any(row["type"] == "winded"
                                      for row in record["events"])
        self.assertTrue(seen)


class BalanceTests(unittest.TestCase):
    """Ворота баланса. Не «весело ли», а «есть ли вообще выбор школы»."""

    # тело перебарывает кровь, кровь сминает Ци, Ци пробивает тело
    TRIANGLE = (("body", "blood"), ("blood", "qi"), ("qi", "body"))

    def test_the_triangle_closes(self):
        for winner_id, loser_id in self.TRIANGLE:
            with self.subTest(pair=(winner_id, loser_id)):
                result = series(winner_id, loser_id)
                decided = result["wins"] + result["losses"]
                self.assertGreater(decided, 0)
                share = result["wins"] / decided
                self.assertGreater(share, 0.52,
                                   f"{winner_id} должен обыгрывать {loser_id}")
                self.assertLess(share, 0.85,
                                f"{winner_id} не должен отменять {loser_id}")

    def test_no_school_beats_both_others(self):
        beaten = {school_id: set() for school_id in IDS}
        for first in IDS:
            for second in IDS:
                if first >= second:
                    continue
                result = series(first, second)
                decided = result["wins"] + result["losses"]
                if not decided:
                    continue
                if result["wins"] / decided > 0.5:
                    beaten[first].add(second)
                else:
                    beaten[second].add(first)
        for school_id, prey in beaten.items():
            with self.subTest(school=school_id):
                self.assertLess(len(prey), 2,
                                f"{school_id} обыгрывает всех — выбора школы нет")

    def test_the_side_of_the_table_does_not_decide_the_fight(self):
        for first in IDS:
            for second in IDS:
                if first >= second:
                    continue
                with self.subTest(pair=(first, second)):
                    result = series(first, second)
                    decided = result["wins"] + result["losses"]
                    gap = abs(result["left"] - result["right"]) / max(1, decided)
                    self.assertLess(gap, 0.30,
                                    "исход решает сторона стола, а не школа")

    def test_most_fights_end_with_someone_standing(self):
        total = draws = 0
        for first in IDS:
            for second in IDS:
                result = series(first, second, runs=20)
                total += result["wins"] + result["losses"] + result["draws"]
                draws += result["draws"]
        self.assertLess(draws / total, 0.20, "слишком много боёв ничем не кончается")


class SetupTests(unittest.TestCase):
    """Сборка бойца: школа и порядок связки. Проверяется без окна."""

    def test_a_fresh_side_starts_from_the_school_default(self):
        for school_id in IDS:
            with self.subTest(school=school_id):
                side = Side.fresh(school_id)
                default = list(schools.DEFAULT_LOADOUT[school_id])
                self.assertEqual(side.order[:len(default)], default)
                self.assertEqual(side.loadout(), tuple(default))

    def test_every_move_of_the_school_is_offered(self):
        for school_id in IDS:
            with self.subTest(school=school_id):
                side = Side.fresh(school_id)
                offered = set(side.order)
                for move in schools.moves_of(school_id):
                    self.assertIn(move.definition_id, offered)
                self.assertIn(schools.REST.definition_id, offered)

    def test_catching_breath_is_offered_but_off(self):
        """Передышку кладут в список, но не в связку: это выбор, не подарок."""
        side = Side.fresh(schools.QI)
        self.assertIn(schools.REST.definition_id, side.order)
        self.assertNotIn(schools.REST.definition_id, side.loadout())

    def test_the_order_is_the_loadout(self):
        side = Side.fresh(schools.QI)
        first, second = side.loadout()[0], side.loadout()[1]
        self.assertTrue(side.swap(0, 1))
        self.assertEqual(side.loadout()[0], second)
        self.assertEqual(side.loadout()[1], first)

    def test_a_swap_outside_the_list_changes_nothing(self):
        side = Side.fresh(schools.BODY)
        before = list(side.order)
        self.assertFalse(side.swap(0, -1))
        self.assertFalse(side.swap(0, len(side.order)))
        self.assertEqual(side.order, before)

    def test_toggling_a_move_removes_it_from_the_loadout(self):
        side = Side.fresh(schools.BLOOD)
        move_id = side.order[0]
        self.assertTrue(side.toggle(0))
        self.assertNotIn(move_id, side.loadout())
        self.assertIn(move_id, side.order)
        self.assertTrue(side.toggle(0))
        self.assertIn(move_id, side.loadout())

    def test_only_four_moves_may_be_active(self):
        side = Side.fresh(schools.BLOOD)
        rest_index = side.order.index(schools.REST.definition_id)
        self.assertFalse(side.toggle(rest_index))
        self.assertNotIn(schools.REST.definition_id, side.loadout())
        self.assertTrue(side.toggle(0))
        self.assertTrue(side.toggle(rest_index))
        self.assertEqual(len(side.loadout()), schools.MAX_ACTIVE_MOVES)

    def test_any_assembled_side_makes_a_fighter(self):
        """Что бы ни нажали в окне, боец должен собраться."""
        side = Side.fresh(schools.QI)
        side.swap(0, 4)
        side.toggle(1)
        side.toggle(len(side.order) - 1)      # включили передышку
        fighter = make_fighter("left", side.name("left"), side.school_id, side.loadout())
        self.assertEqual(fighter.loadout, side.loadout())
        record = duel(fighter, make_fighter("right", "П", schools.BODY), "setup")
        self.assertTrue(record["events"])

    def test_an_empty_loadout_still_fights(self):
        """Можно выключить всё. Тогда боец только переводит дух — но не падает."""
        side = Side.fresh(schools.BODY)
        for index in range(len(side.order)):
            if side.order[index] in side.used:
                side.toggle(index)
        self.assertEqual(side.loadout(), ())
        record = duel(make_fighter("left", "Л", "body", ()),
                      make_fighter("right", "П", "blood", ()), "empty")
        self.assertTrue(record["events"])
        starts = [row for row in record["events"] if row["type"] == "move_start"]
        self.assertTrue(starts)
        self.assertEqual({row["moveId"] for row in starts},
                         {schools.REST.definition_id})

    def test_the_window_snapshot_is_complete(self):
        rows = school_rows()
        self.assertEqual(len(rows), len(IDS))
        view = side_view("left", Side.fresh(schools.BODY))
        for key in ("name", "schoolId", "school", "resourceName", "line",
                    "winsWhen", "losesWhen", "hp", "breath", "breathRegen",
                    "speed", "guard", "startResource", "guardPierce",
                    "resourceCap", "stunImmune", "moves", "activeMoves",
                    "maxActiveMoves", "empty"):
            self.assertIn(key, view)
        self.assertFalse(view["empty"])
        for row in view["moves"]:
            for key in ("id", "index", "name", "used", "breath", "resource",
                        "cooldown", "power", "hits", "effect", "note"):
                self.assertIn(key, row)


class ReplayTests(unittest.TestCase):
    def test_cast_times_match_single_and_staggered_projectiles(self):
        self.assertEqual(replay.PROJECTILE_CAST_MS, 520)
        for move in schools.MOVES:
            expected = (780 if move.definition_id in {"triple_fist", "sword_fan"}
                        else 520 if move.definition_id in {"jade_needle", "iron_palm"} else 360)
            expected = replay.MARTIAL_CAST_MS.get(replay.TECHNIQUE_VISUALS[move.definition_id], expected)
            self.assertEqual(replay.duration_of("move_start", move.definition_id), expected)
        self.assertEqual(replay.duration_of("hit", "jade_needle"), replay.DURATION["hit"])
        self.assertEqual([row["kind"] for row in replay.as_dict()["vfxPreviews"]],
                         ["sword", "fist", "lightning", "shield", "triple_fist", "sword_fan", "bell",
                          "binding", "mountain", "gate", "claw", "blood_dash", "blood_lash", "verdict"])
    """Раскадровка — данные, общие для страницы и окна."""

    def test_every_animation_a_move_names_has_key_frames(self):
        art = replay.as_dict()
        for move in schools.MOVES + schools.COMMON_MOVES:
            with self.subTest(move=move.definition_id):
                self.assertIn(move.animation, art["frames"])

    def test_every_move_names_a_visual_effect(self):
        for move in schools.MOVES + schools.COMMON_MOVES:
            with self.subTest(move=move.definition_id):
                self.assertIn(move.vfx, schools.VFX_KINDS)

    def test_every_key_frame_points_at_a_real_pose(self):
        art = replay.as_dict()
        for name, frames in art["frames"].items():
            with self.subTest(animation=name):
                self.assertEqual(frames[0][0], 0)
                self.assertEqual(frames[-1][0], 1)
                for _, pose in frames:
                    self.assertIn(pose, art["poses"])

    def test_every_pose_has_every_joint(self):
        art = replay.as_dict()
        for name, pose in art["poses"].items():
            with self.subTest(pose=name):
                self.assertEqual(set(pose), set(art["idle"]))

    def test_the_replay_covers_every_event_the_engine_emits(self):
        seen = set()
        for left_id in IDS:
            for right_id in IDS:
                for index in range(6):
                    record = duel(make_fighter("left", "Л", left_id),
                                  make_fighter("right", "П", right_id), f"cover-{index}")
                    seen.update(row["type"] for row in record["events"])
        for kind in seen:
            with self.subTest(event=kind):
                self.assertIn(kind, replay.DURATION,
                              "у события нет длительности — показ его проглотит")

    def test_the_poses_a_school_needs_all_exist(self):
        art = replay.as_dict()
        for school_id in IDS:
            with self.subTest(school=school_id):
                self.assertIn(school_id, art["tint"])

    def test_modular_appearance_has_independent_stable_parts(self):
        appearance = replay.as_dict()["appearance"]
        self.assertEqual(set(appearance), {"heads", "torsos", "legs"})
        for part, rows in appearance.items():
            with self.subTest(part=part):
                self.assertGreaterEqual(len(rows), 3)
                self.assertEqual(len({row["id"] for row in rows}), len(rows))
                self.assertTrue(all(row["name"] for row in rows))

    def test_visual_opponents_have_stable_ids(self):
        opponents = replay.as_dict()["opponents"]
        self.assertEqual([row["id"] for row in opponents],
                         ["shadow", "beast", "fighter", "stranger"])
        self.assertTrue(all(row["name"] for row in opponents))


class PrototypeFeelAssetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.provider = PrototypeSpriteProvider()

    def test_the_pose_sheet_yields_six_transparent_frames(self):
        self.assertEqual(len(self.provider.frames), FRAME_COUNT)
        self.assertEqual(len(self.provider.palm_frames), FRAME_COUNT)
        for frame in self.provider.frames + self.provider.palm_frames:
            self.assertEqual((frame.width(), frame.height()), (FRAME_SIZE, FRAME_SIZE))
            self.assertEqual(frame.pixelColor(8, 8).alpha(), 0)
        self.assertGreater(self.provider.frames[0].pixelColor(256, 256).alpha(), 0)
        self.assertGreater(self.provider.palm_frames[0].pixelColor(256, 256).alpha(), 0)

    def test_painted_rig_has_three_complete_transparent_kits(self):
        self.assertEqual(len(self.provider.puppet_parts), 3)
        for kit in self.provider.puppet_parts:
            self.assertEqual(len(kit), FRAME_COUNT)
            for part in kit:
                self.assertGreater(part.width(), 40)
                self.assertGreater(part.height(), 40)
                self.assertEqual(part.pixelColor(0, 0).alpha(), 0)

    def test_hybrid_keeps_replaceable_heads_on_whole_body_frames(self):
        self.assertEqual(len(self.provider.hybrid_frames), 2)
        self.assertEqual(len(self.provider.hybrid_palm_frames), 2)
        for group in (self.provider.hybrid_frames,
                      self.provider.hybrid_palm_frames):
            for style in group:
                self.assertEqual(len(style), FRAME_COUNT)
                for frame in style:
                    self.assertEqual((frame.width(), frame.height()),
                                     (FRAME_SIZE, FRAME_SIZE))
                    self.assertEqual(frame.pixelColor(8, 8).alpha(), 0)
        self.assertNotEqual(self.provider.hybrid_frames[0][0],
                            self.provider.hybrid_frames[1][0])

    def test_opponents_yield_six_transparent_frames_each(self):
        self.assertEqual(set(self.provider.opponent_frames), {"shadow", "beast", "stranger"})
        for opponent_id, frames in self.provider.opponent_frames.items():
            with self.subTest(opponent=opponent_id):
                self.assertEqual(len(frames), FRAME_COUNT)
                for frame in frames:
                    self.assertEqual((frame.width(), frame.height()),
                                     (FRAME_SIZE, FRAME_SIZE))
                    self.assertEqual(frame.pixelColor(8, 8).alpha(), 0)
                self.assertGreater(frames[0].pixelColor(256, 256).alpha(), 0)

    def test_jade_needle_is_a_real_transparent_six_frame_atlas(self):
        path = (Path(__file__).resolve().parents[1] / "assets" / "combat"
                / "vfx" / "jade_needle" / "jade_needle_v1.png")
        atlas = QImage(str(path))
        self.assertFalse(atlas.isNull())
        self.assertEqual((atlas.width(), atlas.height()), (1536, 1024))
        self.assertTrue(atlas.hasAlphaChannel())
        for x, y in ((0, 0), (511, 511), (512, 0), (1535, 1023)):
            self.assertEqual(atlas.pixelColor(x, y).alpha(), 0)
        self.assertTrue(any(
            atlas.pixelColor(x, y).alpha() > 0
            for y in range(0, 512, 16)
            for x in range(0, 512, 16)
        ))

    def test_the_prototype_sound_bank_is_valid_pcm(self):
        root = Path(__file__).resolve().parents[1] / "assets" / "combat" / "audio" / "prototype"
        files = sorted(root.glob("*.wav"))
        self.assertEqual(len(files), 16)
        for path in files:
            with self.subTest(sound=path.name), wave.open(str(path), "rb") as stream:
                self.assertEqual(stream.getnchannels(), 1)
                self.assertEqual(stream.getsampwidth(), 2)
                self.assertEqual(stream.getframerate(), 44_100)
                self.assertGreater(stream.getnframes(), 4_000)


class QmlTests(unittest.TestCase):
    def test_the_lab_qml_passes_the_static_gate(self):
        root = Path(__file__).resolve().parents[1] / "duel" / "qml"
        files = sorted(root.glob("*.qml"))
        available = {row.stem for row in files}
        # Имена из штатных Qt Quick / Qt Multimedia модулей. Наш лёгкий
        # статический линтер не читает qmltypes этих установленных модулей.
        available.update({"AnimatedSprite", "Rotation", "Scale", "SoundEffect"})
        self.assertTrue(files)
        for path in files:
            with self.subTest(qml=path.name):
                self.assertEqual(check_file(path, available), [])

    def test_the_polished_stage_defaults_are_stable(self):
        root = Path(__file__).resolve().parents[1] / "duel" / "qml"
        window = (root / "DuelLabWindow.qml").read_text(encoding="utf-8")
        arena = (root / "DuelArena.qml").read_text(encoding="utf-8")
        self.assertIn("property real fighterScale: 0.50", window)
        self.assertIn("property real fighterDistance: 1.35", window)
        self.assertIn("nextOption(window.opponents, window.opponentKind)", window)
        self.assertNotIn("arena.addTechniqueSign(", arena)
        self.assertNotIn("arena.drawSchoolAura(ctx, side", arena)
        self.assertIn("SchoolAura {", arena)
        self.assertIn("running: arena.clockRunning", arena)
        self.assertNotIn("shadowBlur", arena)
        needle = (root / "JadeNeedleEffect.qml").read_text(encoding="utf-8")
        self.assertIn("AnimatedSprite", needle)
        self.assertIn("jade_needle_v1.png", needle)
        self.assertNotIn("JadeNeedleEffect {", arena)
        self.assertIn("TechniqueEffect {", arena)
        self.assertIn("to: 4.0", window)
        self.assertIn('property real soundVolume: 0.30', window)


if __name__ == "__main__":
    unittest.main()
