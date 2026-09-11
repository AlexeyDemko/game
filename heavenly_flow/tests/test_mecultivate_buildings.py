"""Место как несколько домов.

Прежняя сцена раскладывала дела точками по картинке: точек бывало одна-две,
ложились они по фиксированной сетке и висели криво, а понять, где ты стоишь и
что здесь вообще есть, было нельзя.

Проверяется не наличие списка домов, а то, ради чего он введён: у каждого дела
места есть адрес, дом виден целиком ещё до того, как станет доступен, и
хозяйство с ремеслом лежат там, где им место, а не отдельной колонкой сбоку.
"""

from __future__ import annotations

import unittest

from core.mecultivate import buildings, jobs
from core.mecultivate import prototype_content as content
from core.mecultivate.province import CURATED_SEEDS
from core.mecultivate.prototype_state import PrototypeState

PLACES = tuple(row.definition_id for row in content.PLACES)


def local_ids(place_id: str) -> list[str]:
    return [row.definition_id for row in content.ACTIVITIES
            if row.place_id == place_id and row.surface == "local"
            and not jobs.superseded_by(row.definition_id)
            and row.definition_id not in content.RETIRED_ACTIVITIES]


class DefinitionTests(unittest.TestCase):
    def test_every_place_has_doors_and_not_a_wall_of_them(self):
        """Дверей должно быть столько, чтобы их можно было прочитать сразу."""
        for place_id in PLACES:
            with self.subTest(place=place_id):
                rows = buildings.buildings_at(place_id)
                self.assertGreaterEqual(len(rows), 2, place_id)
                self.assertLessEqual(len(rows), 5, place_id)
                for row in rows:
                    self.assertTrue(row.name)
                    self.assertTrue(row.line)

    def test_every_deed_of_a_place_has_an_address(self):
        """Дело без дома — это дело, до которого нельзя дойти."""
        for place_id in PLACES:
            with self.subTest(place=place_id):
                self.assertEqual(
                    [], buildings.homeless_activities(place_id, local_ids(place_id)))

    def test_no_deed_lives_in_two_houses_at_once(self):
        seen: dict[str, str] = {}
        for row in buildings.BUILDINGS:
            for activity_id in row.activity_ids:
                self.assertNotIn(activity_id, seen,
                                 f"{activity_id}: {seen.get(activity_id)} и {row.definition_id}")
                seen[activity_id] = row.definition_id

    def test_a_house_only_holds_deeds_of_its_own_place(self):
        for row in buildings.BUILDINGS:
            for activity_id in row.activity_ids:
                definition = next(
                    (item for item in content.ACTIVITIES
                     if item.definition_id == activity_id), None)
                self.assertIsNotNone(definition, activity_id)
                self.assertEqual(row.place_id, definition.place_id, activity_id)

    def test_the_retired_errands_kept_no_address(self):
        for retired in jobs.SUPERSEDED:
            self.assertIsNone(buildings.building_of_activity(retired), retired)

    def test_the_panels_of_a_place_are_not_duplicated(self):
        for place_id in PLACES:
            panels = [row.panel for row in buildings.buildings_at(place_id)
                      if row.panel]
            self.assertEqual(len(panels), len(set(panels)), place_id)


class ProjectionTests(unittest.TestCase):
    def test_the_scene_shows_the_houses_of_the_place_it_stands_in(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        rows = state.presentation()["buildings"]

        self.assertTrue(rows)
        self.assertEqual([row.definition_id for row in
                          buildings.buildings_at("reed_bay")],
                         [row["id"] for row in rows])
        self.assertIn("Лавка перевозчика", [row["name"] for row in rows])

    def test_a_closed_door_is_still_a_door(self):
        """Игрок должен знать, что здесь бывает, до того как это откроется."""
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        pier = next(row for row in state.presentation()["buildings"]
                    if row["id"] == "reed_pier")

        self.assertGreater(len(pier["activities"]), 1)
        # Что-то на причале открыто с первого дня, остальное — после работы,
        # но видно и то и другое.
        self.assertGreater(pier["open"], 0)
        self.assertGreater(pier["closed"], 0)
        closed = next(row for row in pier["activities"] if not row["available"])
        self.assertTrue(closed["reason"])

    def test_the_shop_is_a_door_and_not_a_column_on_the_side(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        panels = {row["id"]: row["panel"] for row in state.presentation()["buildings"]}

        self.assertEqual("shop", panels["reed_shop"])
        self.assertTrue(state.presentation()["shop"]["goods"])

    def test_the_road_has_no_houses(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        state.x, state.y = 0.5, 0.5

        self.assertEqual([], state.buildings_view())

    def test_a_house_never_shows_what_the_board_replaced(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        shown = {card["id"] for row in state.presentation()["buildings"]
                 for card in row["activities"]}

        for retired in jobs.SUPERSEDED:
            self.assertNotIn(retired, shown)


if __name__ == "__main__":
    unittest.main()
