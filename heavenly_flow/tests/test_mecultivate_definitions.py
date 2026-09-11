"""B2a: определения 3×6×3, валидация контента и честные причины отказа.

Каждый случай здесь соответствует строке контракта B2 из раздела 11
производственного плана. Тесты не запускают Qt и не трогают Path of Ascension.
"""

from __future__ import annotations

import json
import unittest

from core.mecultivate import definitions
from core.mecultivate.cultivation import (
    BuildRuntime,
    PRINCIPLE_CAP_REACHED,
    PRINCIPLE_CONFLICT,
    PRINCIPLE_VESSEL_MISMATCH,
    REASON_TEXT,
    VESSEL_BLOCKED_BY_FLAW,
    VESSEL_NOT_CHOSEN,
    BUILD_LOCKED,
)
from core.mecultivate.definitions.flaws import ANSWER_PRINCIPLE, ANSWER_VESSEL
from core.mecultivate.prototype_state import PrototypeState
from core.mecultivate.validation import (
    MIN_AFFECTED_SYSTEMS,
    MIN_ELIGIBLE_VESSELS,
    MIN_FLAW_ANSWERS,
    validate_definitions,
)


class DefinitionTests(unittest.TestCase):
    def test_content_passes_its_own_validator(self):
        self.assertEqual(validate_definitions(), [])

    def test_vertical_slice_has_three_by_six_by_three(self):
        self.assertEqual(len(definitions.FLAWS), 3)
        self.assertEqual(len(definitions.VESSELS), 3)
        self.assertEqual(len(definitions.PRINCIPLES), 6)

    def test_every_id_is_unique_and_resolvable(self):
        ids = ([row.definition_id for row in definitions.FLAWS]
               + [row.definition_id for row in definitions.VESSELS]
               + [row.definition_id for row in definitions.PRINCIPLES])
        self.assertEqual(len(ids), len(set(ids)))
        for row in definitions.FLAWS:
            self.assertIs(definitions.flaw(row.definition_id), row)
        for row in definitions.VESSELS:
            self.assertIs(definitions.vessel(row.definition_id), row)
        for row in definitions.PRINCIPLES:
            self.assertIs(definitions.principle(row.definition_id), row)

    def test_every_principle_touches_at_least_two_systems_and_two_vessels(self):
        for row in definitions.PRINCIPLES:
            self.assertGreaterEqual(len(set(row.affected_systems)), MIN_AFFECTED_SYSTEMS,
                                    row.definition_id)
            self.assertGreaterEqual(len(set(row.eligible_vessels)), MIN_ELIGIBLE_VESSELS,
                                    row.definition_id)
            self.assertTrue(row.breakthrough_hook.strip(), row.definition_id)

    def test_conflicts_and_synergies_are_symmetric(self):
        for row in definitions.PRINCIPLES:
            for other_id in row.conflict_principles:
                other = definitions.principle(other_id)
                self.assertIn(row.definition_id, other.conflict_principles)
            for other_id in row.synergy_principles:
                other = definitions.principle(other_id)
                self.assertIn(row.definition_id, other.synergy_principles)

    def test_every_flaw_has_at_least_two_independent_answers(self):
        for row in definitions.FLAWS:
            self.assertGreaterEqual(len(row.answers), MIN_FLAW_ANSWERS, row.definition_id)
            refs = row.answers_of_kind(ANSWER_VESSEL) + row.answers_of_kind(ANSWER_PRINCIPLE)
            self.assertTrue(refs, row.definition_id)
            for ref in row.answers_of_kind(ANSWER_VESSEL):
                self.assertNotIn(ref, row.blocked_vessels)

    def test_validator_catches_a_broken_reference(self):
        """Валидатор должен уметь провалиться, иначе он декорация."""
        from core.mecultivate.definitions.principles import PrincipleDefinition
        broken = PrincipleDefinition(
            "broken_ref", "Сломанный", "ничего", "ничего", "ничего",
            ("combat", "activity"), ("bones", "no_such_vessel"), "крюк")
        problems = validate_definitions(principles=definitions.PRINCIPLES + (broken,))
        self.assertTrue(any("no_such_vessel" in row for row in problems))
        self.assertEqual(validate_definitions(), [])

    def test_validator_catches_a_flaw_with_one_ending(self):
        from core.mecultivate.definitions.flaws import ANSWER_VESSEL, FlawAnswer, FlawDefinition
        single = FlawDefinition(
            "single_answer", "Один путь", "строка", "закрыто", "проблема",
            (FlawAnswer("only", ANSWER_VESSEL, "bones", "единственный ответ"),),
            "ничего", "ничего", runtime_ready=True)
        problems = validate_definitions(flaws=(single,))
        self.assertTrue(any("единственная правильная концовка" in row for row in problems))


class CompatibilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.runtime = BuildRuntime(flaw_id="empty_qi_sea")

    def test_matrix_covers_every_pair_and_explains_every_refusal(self):
        matrix = self.runtime.vessel_matrix()
        self.assertEqual(len(matrix), len(definitions.FLAWS) * len(definitions.VESSELS))
        pairs = {(row["flaw"], row["vessel"]) for row in matrix}
        self.assertEqual(len(pairs), len(matrix))
        for row in matrix:
            self.assertTrue(row["reasonCode"])
            if not row["allowed"]:
                self.assertTrue(row["reason"], row)

    def test_every_flaw_keeps_at_least_one_open_vessel(self):
        for flaw in definitions.FLAWS:
            allowed = [row for row in self.runtime.vessel_matrix()
                       if row["flaw"] == flaw.definition_id and row["allowed"]]
            self.assertTrue(allowed, flaw.definition_id)

    def test_the_empty_sea_closes_the_dantian_with_a_reason(self):
        runtime = BuildRuntime(flaw_id="empty_qi_sea")
        verdict = runtime.can_choose_vessel("dantian")
        self.assertFalse(verdict.ok)
        self.assertEqual(verdict.reason_code, VESSEL_BLOCKED_BY_FLAW)
        self.assertIn("Пустое море", verdict.text)

    def test_every_slice_flaw_can_be_chosen_and_carries_a_rule(self):
        """B2b: pending-кодов больше нет, все три изъяна выбираются."""
        for flaw in definitions.FLAWS:
            runtime = BuildRuntime(flaw_id="empty_qi_sea")
            result = runtime.choose_flaw(flaw.definition_id)
            self.assertTrue(result.ok, flaw.definition_id)
            self.assertEqual(runtime.flaw_id, flaw.definition_id)
            self.assertEqual(runtime.rule.definition_id, flaw.definition_id)
            self.assertTrue(flaw.runtime_ready, flaw.definition_id)

    def test_every_slice_vessel_can_be_chosen_and_carries_a_loop(self):
        for vessel in definitions.VESSELS:
            runtime = BuildRuntime(flaw_id="devouring_blood")
            self.assertFalse(runtime.choose_vessel(vessel.definition_id).ok,
                             "ненайденное основание нельзя выбрать")
            runtime.reveal_vessel(vessel.definition_id)
            result = runtime.choose_vessel(vessel.definition_id)
            self.assertTrue(result.ok, vessel.definition_id)
            self.assertEqual(runtime.loop.definition_id, vessel.definition_id)
            self.assertTrue(vessel.runtime_ready, vessel.definition_id)

    def test_no_pending_reason_codes_remain(self):
        for code in REASON_TEXT:
            self.assertNotIn("pending", code)

    def test_offer_lists_three_flaws_with_their_availability(self):
        offer = self.runtime.flaw_offer()
        self.assertEqual(len(offer), 3)
        self.assertEqual(sum(1 for row in offer if row["chosen"]), 1)
        for row in offer:
            self.assertTrue(row["reasonCode"])
            self.assertGreaterEqual(row["answers"], MIN_FLAW_ANSWERS)


class PrincipleAcceptanceTests(unittest.TestCase):
    def _bones_runtime(self, cap: int = 5) -> BuildRuntime:
        runtime = BuildRuntime(flaw_id="empty_qi_sea", principle_cap=cap)
        # B2c: вместилище выбирается только из найденного в мире.
        runtime.reveal_vessel("bones")
        self.assertTrue(runtime.choose_vessel("bones").ok)
        return runtime

    def test_a_principle_needs_a_vessel_first(self):
        runtime = BuildRuntime(flaw_id="empty_qi_sea")
        runtime.reveal_vessel("bones")
        result = runtime.accept_principle("broken_holds_better")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, VESSEL_NOT_CHOSEN)

    def test_a_principle_that_does_not_fit_the_vessel_is_refused(self):
        runtime = self._bones_runtime()
        result = runtime.accept_principle("do_not_hoard")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, PRINCIPLE_VESSEL_MISMATCH)

    def test_a_conflicting_principle_is_accepted_as_a_price(self):
        """Раздел 4.6 плана: противоречие не запрещает билд, а стоит на прорыве."""
        runtime = self._bones_runtime()
        self.assertTrue(runtime.accept_principle("yield_to_force").ok)

        result = runtime.accept_principle("held_is_not_given")
        self.assertTrue(result.ok)
        self.assertEqual(result.reason_code, PRINCIPLE_CONFLICT)
        self.assertIn("Уступи силе", result.text)
        self.assertIn("conflict_created", result.events)

        self.assertEqual(runtime.principle_ids, ["yield_to_force", "held_is_not_given"])
        self.assertEqual(runtime.conflicts(), [("yield_to_force", "held_is_not_given")])

    def test_a_principle_without_contradiction_reports_no_conflict(self):
        runtime = self._bones_runtime()
        self.assertTrue(runtime.accept_principle("broken_holds_better").ok)
        result = runtime.accept_principle("witness")
        self.assertTrue(result.ok)
        self.assertEqual(result.reason_code, "ok")
        self.assertNotIn("conflict_created", result.events)
        self.assertEqual(runtime.conflicts(), [])

    def test_the_offer_warns_about_a_conflict_without_hiding_the_principle(self):
        runtime = self._bones_runtime()
        runtime.accept_principle("yield_to_force")
        row = next(row for row in runtime.principle_offer()
                   if row["id"] == "held_is_not_given")
        self.assertTrue(row["available"])
        self.assertEqual(row["conflictsWith"], ["yield_to_force"])
        self.assertTrue(row["warning"])

    def test_three_compatible_principles_fit_the_cap_and_the_fourth_does_not(self):
        """Cap=3: три совместимых принимаются, четвёртый отклоняется по cap."""
        runtime = self._bones_runtime(cap=3)
        compatible = ("broken_holds_better", "witness", "yield_to_force")
        for principle_id in compatible:
            result = runtime.accept_principle(principle_id)
            self.assertTrue(result.ok, principle_id)
            self.assertNotIn("conflict_created", result.events, principle_id)
        self.assertEqual(runtime.conflicts(), [])

        result = runtime.accept_principle("held_is_not_given")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, PRINCIPLE_CAP_REACHED)
        self.assertEqual(runtime.principle_ids, list(compatible))

    def test_the_design_cap_stays_between_three_and_five(self):
        self.assertGreaterEqual(definitions.PRINCIPLE_CAP_DEFAULT, definitions.PRINCIPLE_CAP_MIN)
        self.assertEqual(definitions.PRINCIPLE_CAP_MIN, 3)
        self.assertEqual(definitions.PRINCIPLE_CAP_DEFAULT, 5)

    def test_every_reason_code_has_a_sentence_for_the_player(self):
        for code, text in REASON_TEXT.items():
            if code == "ok":
                continue
            self.assertTrue(text.strip(), code)


class RunIntegrationTests(unittest.TestCase):
    def test_the_run_starts_with_a_provisional_flaw_and_an_offer(self):
        state = PrototypeState(seed="b2a")
        payload = state.presentation()
        self.assertEqual(payload["build"]["flawId"], "empty_qi_sea")
        self.assertEqual(len(payload["flawOffer"]), 3)
        self.assertFalse(payload["build"]["locked"])

    def test_the_choice_closes_once_the_run_begins(self):
        state = PrototypeState(seed="b2a-lock")
        self.assertTrue(state.choose_flaw("empty_qi_sea").ok)
        state.dismiss_notice()
        state.set_paused(False)
        state.set_destination(0.500, 0.580)
        self.assertTrue(state.presentation()["build"]["locked"])
        result = state.choose_flaw("torn_meridians")
        self.assertFalse(result.ok)
        self.assertEqual(result.reason_code, BUILD_LOCKED)

    def test_projection_shows_only_what_the_hero_carries(self):
        state = PrototypeState(seed="b2a-projection")
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        state.accept_principle("broken_holds_better")
        payload = state.presentation()
        json.dumps(payload, ensure_ascii=False)

        accepted = {row["id"] for row in payload["build"]["principles"]}
        self.assertEqual(accepted, {"broken_holds_better"})

        # Сравниваем значения, а не подстроки: id изъяна devouring_blood
        # законно содержит имя вместилища blood.
        values = set(_string_values(payload))
        for principle in definitions.PRINCIPLES:
            if principle.definition_id in accepted:
                continue
            self.assertNotIn(principle.definition_id, values, principle.definition_id)
        for vessel in definitions.VESSELS:
            if vessel.definition_id == "bones":
                continue
            self.assertNotIn(vessel.definition_id, values, vessel.definition_id)

    def test_projection_shows_the_conflict_and_keeps_both_principles(self):
        state = PrototypeState(seed="b2a-conflict")
        state.reveal_vessel("bones")
        state.choose_vessel("bones")
        self.assertTrue(state.accept_principle("yield_to_force").ok)
        result = state.accept_principle("held_is_not_given")
        self.assertTrue(result.ok)

        build = state.presentation()["build"]
        accepted = [row["id"] for row in build["principles"]]
        self.assertEqual(accepted, ["yield_to_force", "held_is_not_given"])
        self.assertEqual(len(build["conflicts"]), 1)
        self.assertEqual(build["conflicts"][0]["first"], "yield_to_force")
        self.assertEqual(build["conflicts"][0]["second"], "held_is_not_given")
        self.assertTrue(build["conflicts"][0]["secondName"])

    def test_build_is_part_of_the_reproducible_snapshot(self):
        first = PrototypeState(seed="b2a-snapshot")
        second = PrototypeState(seed="b2a-snapshot")
        first.reveal_vessel("bones")
        second.reveal_vessel("bones")
        first.choose_vessel("bones")
        second.choose_vessel("bones")
        self.assertEqual(first.snapshot()["build"], second.snapshot()["build"])
        self.assertEqual(first.snapshot()["build"]["vessel_id"], "bones")


def _string_values(payload) -> list[str]:
    """Каждая строка снимка как отдельное значение, включая ключи вложенных карт."""
    found: list[str] = []
    if isinstance(payload, dict):
        for key, value in payload.items():
            found.append(str(key))
            found.extend(_string_values(value))
    elif isinstance(payload, list):
        for value in payload:
            found.extend(_string_values(value))
    elif isinstance(payload, str):
        found.append(payload)
    return found


if __name__ == "__main__":
    unittest.main()
