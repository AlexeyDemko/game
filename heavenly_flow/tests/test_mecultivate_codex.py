"""Справочник: записи появляются от действий, а не выдаются наперёд.

Проверяется контракт данных, а не картинка. Главное утверждение вехи: в
справочнике не может оказаться ничего, чего герой не встретил, и каждая запись
говорит, откуда она и насколько ей можно верить.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import codex
from core.mecultivate import prototype_content as content
from core.mecultivate.prototype_state import PrototypeState


def clear(state: PrototypeState) -> None:
    state.dismiss_notice()
    state.set_paused(False)


def place_hero(state: PrototypeState, x: float, y: float) -> None:
    state.x, state.y = x, y


def ids(state: PrototypeState) -> set[str]:
    return {row["id"] for row in codex.entries(state)}


def section(state: PrototypeState, section_id: str) -> list[dict]:
    return [row for row in codex.entries(state) if row["section"] == section_id]


def finish_activity(state: PrototypeState, activity_id: str, guard: int = 4000) -> None:
    """Довести занятие до конца, разгребая паузы и уведомления."""
    definition = next(row for row in content.ACTIVITIES
                      if row.definition_id == activity_id)
    if definition.place_id:
        place = next(row for row in content.PLACES
                     if row.definition_id == definition.place_id)
        place_hero(state, place.x, place.y)
    assert state.start_activity(activity_id), activity_id
    for _ in range(guard):
        if state.activity is None:
            break
        if state.blocked_by_event() or state.paused:
            clear(state)
        state.advance(1.0)
    clear(state)


class StartTests(unittest.TestCase):
    def test_the_start_holds_only_the_flaw_and_what_is_known_from_childhood(self):
        state = PrototypeState(seed="codex-start")
        sections = {row["id"] for row in state.codex_view()["sections"]}
        self.assertEqual(sections, {"flaw", "place"})

        for row in section(state, "place"):
            self.assertEqual(row["source"], "известно с детства")

    def test_nothing_unfound_leaks_into_the_book(self):
        state = PrototypeState(seed="codex-leak")
        payload = json.dumps(state.presentation()["codex"], ensure_ascii=False)
        for hidden in ("ruined_monastery", "iron_grove", "spirit_spring",
                       "still_pool", "iron_stance", "rumor_bell"):
            self.assertNotIn(hidden, payload)

    def test_every_entry_says_where_it_came_from(self):
        state = PrototypeState(seed="codex-source")
        for row in codex.entries(state):
            self.assertTrue(row["source"])
            self.assertTrue(row["title"])


class GrowthTests(unittest.TestCase):
    def test_a_conversation_adds_a_rumour_with_its_source(self):
        state = PrototypeState(seed="codex-talk")
        clear(state)
        self.assertEqual(section(state, "rumor"), [])
        finish_activity(state, "ask_city_reed")

        rumors = section(state, "rumor")
        self.assertEqual(len(rumors), 1)
        self.assertEqual(rumors[0]["trust"], codex.TRUST_HEARSAY)
        self.assertEqual(rumors[0]["note"], "известен только примерный район")
        self.assertTrue(rumors[0]["source"])

    def test_a_trace_narrows_the_search_and_is_recorded(self):
        state = PrototypeState(seed="codex-trace")
        clear(state)
        state.activity_mastery_xp["riverwork"] = 400
        finish_activity(state, "talk_reed_bay")
        clue = next(row for row in content.CLUES if row.opportunity_id == "ruined_monastery")
        place_hero(state, clue.x, clue.y)
        state.advance(1.0)
        clear(state)

        traces = section(state, "trace")
        self.assertTrue(traces)
        self.assertEqual(traces[0]["note"], "район поиска уточнён")
        self.assertEqual(section(state, "rumor")[0]["note"], "район поиска уточнён следами")

    def test_a_foundation_appears_only_after_the_world_shows_it(self):
        state = PrototypeState(seed="codex-vessel")
        clear(state)
        self.assertEqual(section(state, "vessel"), [])

        state.reveal_vessel("bones")
        vessels = section(state, "vessel")
        self.assertEqual([row["id"] for row in vessels], ["vessel:bones"])
        self.assertEqual(vessels[0]["note"], "")

        state.choose_vessel("bones")
        self.assertEqual(section(state, "vessel")[0]["note"], "текущее основание")

    def test_a_flawed_technique_is_recorded_as_flawed(self):
        state = PrototypeState(seed="codex-technique")
        clear(state)
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        state.build.learn_technique("iron_stance", flawed=True)

        entry = section(state, "technique")[0]
        self.assertEqual(entry["id"], "technique:iron_stance")
        self.assertIn("несовершенный вывод", entry["note"])


def taught(state: PrototypeState, *technique_ids: str) -> PrototypeState:
    """Дать герою уже изученные приёмы, минуя источники и дни."""
    for technique_id in technique_ids:
        state.build.technique_ids.append(technique_id)
        state.build.technique_progress.learn(technique_id)
    return state


class CombatSectionTests(unittest.TestCase):
    """Раздел «Бой» объясняет то, что герой уже умеет, и ничего сверх этого."""

    def _fighter(self, seed: str = "codex-combat") -> PrototypeState:
        state = PrototypeState(seed=seed)
        clear(state)
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        return state

    def test_the_section_stays_shut_until_the_hero_knows_a_move(self):
        state = self._fighter("codex-combat-empty")

        self.assertEqual(section(state, "combat"), [])
        self.assertNotIn("combat", {row["id"] for row in state.codex_view()["sections"]})

    def test_learning_a_move_opens_the_rules_and_one_card(self):
        state = taught(self._fighter(), "bone_lock")

        rows = {row["id"]: row for row in section(state, "combat")}

        self.assertIn("combat:basics", rows)
        self.assertIn("combat:order", rows)
        self.assertIn("combat:move:bone_lock", rows)

    def test_a_card_is_three_to_five_short_lines(self):
        state = taught(self._fighter(), "bone_lock", "block", "iron_stance")

        for row in section(state, "combat"):
            with self.subTest(entry=row["id"]):
                self.assertGreaterEqual(len(row["lines"]), 3)
                self.assertLessEqual(len(row["lines"]), 5)
                for line in row["lines"]:
                    self.assertLessEqual(len(line), 110, line)

    def test_a_card_names_the_result_the_price_and_the_mastery(self):
        state = taught(self._fighter(), "bone_lock")

        card = next(row for row in section(state, "combat")
                    if row["id"] == "combat:move:bone_lock")

        self.assertEqual("Костяной захват", card["title"])
        self.assertIn("18 урона", card["lines"][0])
        self.assertIn("откат", card["lines"][1])
        self.assertTrue(any(line.startswith("Освоение:") for line in card["lines"]))

    def test_the_card_follows_the_chosen_upgrade(self):
        """Справочник берёт числа у подготовки, а не считает их второй раз."""
        state = taught(self._fighter(), "bone_lock")
        before = next(row for row in section(state, "combat")
                      if row["id"] == "combat:move:bone_lock")["lines"][1]

        state.build.technique_progress.records["bone_lock"].experience = 25
        self.assertTrue(state.build.technique_progress.choose_upgrade(
            "bone_lock", "bone_lock:economy"))

        card = next(row for row in section(state, "combat")
                    if row["id"] == "combat:move:bone_lock")
        self.assertNotEqual(before, card["lines"][1])
        self.assertTrue(any(line.startswith("Выбрано:") for line in card["lines"]))

    def test_a_condition_is_written_only_where_it_is_a_gate(self):
        """Условие, пересказывающее цену, — лишняя строка, а не факт."""
        state = taught(self._fighter(), "bone_lock", "block")
        rows = {row["id"]: row for row in section(state, "combat")}

        gated = rows["combat:move:bone_lock"]["lines"]
        plain = rows["combat:move:block"]["lines"]

        self.assertTrue(any("стойкость" in line for line in gated))
        self.assertFalse(any(line.startswith("Требует дыхания") for line in plain))

    def test_defence_is_explained_only_once_it_is_known(self):
        state = taught(self._fighter(), "bone_lock")
        self.assertNotIn("combat:defense", {row["id"] for row in section(state, "combat")})

        state = taught(self._fighter("codex-combat-defence"), "dodge")
        self.assertIn("combat:defense", {row["id"] for row in section(state, "combat")})

    def test_the_resource_line_names_the_chosen_foundation(self):
        bones = taught(self._fighter("codex-combat-bones"), "bone_lock")
        basics = next(row for row in section(bones, "combat")
                      if row["id"] == "combat:basics")

        self.assertTrue(any("закалка" in line for line in basics["lines"]))

    def test_nothing_unlearned_reaches_the_combat_section(self):
        """Ключевое утверждение: справочник не выдаёт каталог приёмов."""
        state = taught(self._fighter("codex-combat-safety"), "bone_lock")
        blob = json.dumps(section(state, "combat"), ensure_ascii=False)

        for hidden in ("five_step_wind", "boiling_step", "spirit_bell",
                       "still_barrier", "stone_root", "Пустые врата"):
            self.assertNotIn(hidden, blob)

    def test_the_section_never_shows_the_enemy_or_the_formulas(self):
        state = taught(self._fighter("codex-combat-enemy"), "bone_lock", "block")
        blob = json.dumps(section(state, "combat"), ensure_ascii=False)

        for hidden in ("разбойник", "Разбойник", "guard_pierce", "power",
                       "needs_resource", "cooldown", "school_id", "seed"):
            self.assertNotIn(hidden, blob)


class FreshnessTests(unittest.TestCase):
    def test_reading_clears_the_mark_and_it_does_not_light_up_again(self):
        state = PrototypeState(seed="codex-fresh")
        clear(state)
        self.assertGreater(codex.fresh_count(state), 0)

        cleared = state.mark_codex_read()
        self.assertGreater(cleared, 0)
        self.assertEqual(codex.fresh_count(state), 0)
        self.assertEqual(state.mark_codex_read(), 0)

    def test_a_new_entry_lights_up_after_reading(self):
        state = PrototypeState(seed="codex-relight")
        clear(state)
        state.mark_codex_read()
        self.assertEqual(codex.fresh_count(state), 0)

        finish_activity(state, "ask_city_reed")
        # Разговор у причала даёт и слух, и знакомство с речной артелью:
        # обе записи обязаны загореться как новые.
        self.assertGreaterEqual(codex.fresh_count(state), 1)
        sections = {row["section"] for row in codex.entries(state) if row["fresh"]}
        self.assertIn("rumor", sections)
        self.assertIn("faction", sections)

    def test_the_book_survives_json_and_the_seen_set_is_saved(self):
        state = PrototypeState(seed="codex-json")
        clear(state)
        state.mark_codex_read()
        json.dumps(state.presentation(), ensure_ascii=False)
        snapshot = state.snapshot()
        json.dumps(snapshot, ensure_ascii=False)
        self.assertEqual(sorted(snapshot["codexSeen"]), sorted(state.codex_seen))

    def test_an_empty_section_is_not_shown_at_all(self):
        state = PrototypeState(seed="codex-empty")
        for row in state.codex_view()["sections"]:
            self.assertTrue(row["entries"])

    def test_a_combat_card_lights_up_like_any_other_entry(self):
        state = PrototypeState(seed="codex-combat-fresh")
        clear(state)
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        state.mark_codex_read()
        self.assertEqual(codex.fresh_count(state), 0)

        taught(state, "bone_lock")

        fresh = {row["id"] for row in codex.entries(state) if row["fresh"]}
        self.assertIn("combat:move:bone_lock", fresh)
        self.assertIn("combat:basics", fresh)


if __name__ == "__main__":
    unittest.main()
