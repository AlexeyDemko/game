from __future__ import annotations

import json
import math
from pathlib import Path
import struct
import unittest

from core.mecultivate import prototype_rules as rules
from core.mecultivate.definitions.base_maps import (
    BASE_MAPS,
    RIVER_ARC,
    base_map_for_layout,
    validate_base_map,
)
from core.mecultivate.definitions.chunks import ANSWER_CATEGORIES, CHUNKS
from core.mecultivate.definitions.landmarks import LANDMARKS, validate_landmarks
from core.mecultivate.province import (
    CURATED_SEEDS,
    MAX_TEXTURE_BUDGET_KIB,
    SAME_BASE_SEEDS,
    assemble,
    validate_definitions,
    validate_province,
)
from core.mecultivate.prototype_state import PrototypeState


class ChunkDefinitionTests(unittest.TestCase):
    def test_exactly_eight_author_chunks_have_stable_unique_ids(self):
        self.assertEqual(8, len(CHUNKS))
        self.assertEqual(8, len({row.definition_id for row in CHUNKS}))
        self.assertEqual([], validate_definitions())

    def test_every_chunk_has_sockets_and_the_full_pool_covers_three_answers(self):
        self.assertTrue(all(row.sockets for row in CHUNKS))
        covered = {category for row in CHUNKS for category in row.answer_categories}
        self.assertEqual(ANSWER_CATEGORIES, covered)

    def test_the_eight_asset_budgets_fit_one_shared_runtime_budget(self):
        self.assertLessEqual(sum(row.texture_budget_kib for row in CHUNKS),
                             MAX_TEXTURE_BUDGET_KIB)

    def test_every_rejected_plate_is_retained_as_a_valid_reference_png(self):
        asset_dir = (Path(__file__).resolve().parents[1]
                     / "ui" / "assets" / "maps" / "mecultivate")
        self.assertEqual(8, len({row.asset_filename for row in CHUNKS}))
        for row in CHUNKS:
            path = asset_dir / row.asset_filename
            self.assertTrue(path.is_file(), path)
            with path.open("rb") as stream:
                header = stream.read(24)
            self.assertEqual(b"\x89PNG\r\n\x1a\n", header[:8], path)
            width, height = struct.unpack(">II", header[16:24])
            self.assertEqual(width, height, path)
            self.assertGreaterEqual(width, 768, path)


class BaseMapTemplateTests(unittest.TestCase):
    def test_all_three_layouts_have_one_valid_authored_landscape_template(self):
        self.assertIs(RIVER_ARC, base_map_for_layout("river_arc"))
        self.assertEqual(3, len(BASE_MAPS))
        for definition in BASE_MAPS:
            self.assertEqual([], validate_base_map(definition), definition.layout_id)
            self.assertEqual(8, len(definition.zones))
            expected_sockets = 11 if definition is RIVER_ARC else 9
            self.assertEqual(expected_sockets, len(definition.sockets))
            self.assertGreater(definition.aspect_ratio, 1.0)

    def test_every_layout_slot_has_one_invisible_zone(self):
        from core.mecultivate.province import LAYOUTS
        for definition in BASE_MAPS:
            layout = next(row for row in LAYOUTS if row.definition_id == definition.layout_id)
            self.assertEqual({row.slot_id for row in layout.slots},
                             {row.slot_id for row in definition.zones})

    def test_routes_cross_authored_water_only_at_declared_points(self):
        for definition in BASE_MAPS:
            crossings = {row.definition_id: row.point for row in definition.crossings}
            self.assertEqual(4, len(crossings))
            for route in definition.route_corridors:
                for crossing_id in route.crossing_ids:
                    self.assertIn(crossings[crossing_id], route.points)

    def test_runtime_qml_no_longer_loads_the_eight_plate_directory(self):
        qml = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
               / "PrototypeMap.qml").read_text(encoding="utf-8")
        self.assertNotIn("loadImage", qml)
        self.assertNotIn("home-lowland.png", qml)
        self.assertIn("assets/maps/mecultivate/landmarks/", qml)
        self.assertIn("Image.PreserveAspectFit", qml)
        self.assertNotIn("Image.PreserveAspectCrop", qml)

    def test_base_map_candidates_are_opaque_landscape_pngs(self):
        for definition in BASE_MAPS:
            path = (Path(__file__).resolve().parents[1] / "ui" / "assets" / "maps"
                    / definition.target_asset_filename)
            self.assertTrue(path.is_file(), path)
            with path.open("rb") as stream:
                header = stream.read(29)
            self.assertEqual(b"\x89PNG\r\n\x1a\n", header[:8])
            width, height = struct.unpack(">II", header[16:24])
            self.assertGreaterEqual(width, 1600)
            self.assertGreaterEqual(height, 900)
            self.assertAlmostEqual(definition.aspect_ratio, width / height, delta=0.002)
            self.assertEqual(2, header[25], "base map must be opaque RGB, not RGBA")

    def test_runtime_landmarks_are_real_small_transparent_pngs(self):
        from PIL import Image
        import numpy as np
        self.assertEqual([], validate_landmarks())
        self.assertEqual(7, len(LANDMARKS))
        root = (Path(__file__).resolve().parents[1] / "ui" / "assets" / "maps"
                / "mecultivate" / "landmarks")
        for definition in LANDMARKS:
            image = Image.open(root / definition.asset_filename)
            self.assertEqual("RGBA", image.mode)
            self.assertEqual((512, 512), image.size)
            alpha = np.asarray(image.getchannel("A"))
            self.assertGreater(float(np.mean(alpha == 0)), 0.30)
            self.assertGreater(float(np.mean((alpha > 0) & (alpha < 240))), 0.002)
            self.assertEqual(0, int(alpha[0, 0]))

    def test_fog_uses_the_same_normalized_radius_as_world_exploration(self):
        qml = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
               / "PrototypeMap.qml").read_text(encoding="utf-8")
        self.assertIn("root.view.visionRadius", qml)
        self.assertIn("ctx.scale(fogCanvas.width, fogCanvas.height)", qml)
        self.assertIn("ctx.createRadialGradient", qml)
        self.assertNotIn('rgba(7, 12, 21, 0.74)', qml)
        self.assertNotIn("0.045 * fogCanvas.width", qml)

    def test_production_map_does_not_double_paint_authored_geography(self):
        qml_root = Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
        map_qml = (qml_root / "PrototypeMap.qml").read_text(encoding="utf-8")
        overlay_qml = (qml_root / "OpportunityOverlay.qml").read_text(encoding="utf-8")
        self.assertNotIn("var waterways = root.baseMap.waterways || []", map_qml)
        self.assertNotIn("var roads = root.view.roads || []", map_qml)
        self.assertNotIn("traceSmoothLine", map_qml)
        self.assertIn("var trail = root.view.trail || []", map_qml)
        self.assertIn("visible: !root.idle", overlay_qml)
        self.assertNotIn("МЕСТО НЕ ВЫБРАНО", overlay_qml)

    def test_static_world_camera_is_larger_than_viewport_and_converts_clicks(self):
        qml = (Path(__file__).resolve().parents[1] / "ui" / "qml" / "mecultivate"
               / "PrototypeMap.qml").read_text(encoding="utf-8")
        self.assertIn("property real worldScale: 2.05", qml)
        self.assertIn("Math.max(1.0, Math.min(3.15", qml)
        self.assertIn("function screenToWorldX", qml)
        self.assertIn("function screenToWorldY", qml)
        self.assertIn("function activatePlace", qml)
        self.assertIn("mecultivateBridge.setDestination(x, y)", qml)
        self.assertIn("root.cameraX -=", qml)
        self.assertIn("onWheel: function(wheel)", qml)
        self.assertIn("root.followHero = true", qml)

    def test_map_uses_fullscreen_chronicle_tab_and_visible_hero_seal(self):
        qml_root = Path(__file__).resolve().parents[1] / "ui" / "qml"
        window = (qml_root / "MeCultivatePrototypeWindow.qml").read_text(encoding="utf-8")
        map_qml = (qml_root / "mecultivate" / "PrototypeMap.qml").read_text(encoding="utf-8")
        chronicle = (qml_root / "mecultivate" / "ChroniclePanel.qml").read_text(encoding="utf-8")

        self.assertIn("visibility: Window.FullScreen", window)
        self.assertIn('sequence: "F11"', window)
        self.assertIn("ChroniclePanel", window)
        self.assertIn('text: "Хроника   L"', window)
        self.assertNotIn("id: logPanel", map_qml)
        self.assertIn('text: "人"', map_qml)
        self.assertIn('text: "ВЫ"', map_qml)
        self.assertIn("z: 20", map_qml)
        self.assertIn("rows.slice().reverse()", chronicle)


class AssemblyTests(unittest.TestCase):
    def test_one_hundred_seeds_are_connected_reachable_and_inside_the_map(self):
        counts = set()
        layouts = set()
        for index in range(100):
            province = assemble(f"b4-matrix-{index}")
            self.assertEqual([], validate_province(province), province.seed)
            counts.add(len(province.chunks))
            layouts.add(province.layout_id)
            for place in province.opportunities:
                days = rules.estimate_travel_days(
                    *province.start_position, place.x, place.y,
                    roads=province.roads, terrain_areas=province.terrain_areas)
                self.assertTrue(math.isfinite(days))
                self.assertGreaterEqual(days, 0)
        self.assertEqual({8}, counts)
        self.assertEqual({"river_arc"}, layouts)

    def test_assembly_is_deterministic_for_the_same_seed(self):
        first = assemble("b4-repeat")
        second = assemble("b4-repeat")
        self.assertEqual(first, second)

    def test_curated_seeds_share_geography_but_start_at_three_origins(self):
        provinces = [assemble(seed) for seed in CURATED_SEEDS]
        self.assertEqual({"river_arc"}, {row.layout_id for row in provinces})
        self.assertEqual(1, len({row.roads for row in provinces}))
        self.assertEqual(3, len({row.start_position for row in provinces}))
        self.assertEqual({"reed_bay", "grey_quarry", "quiet_ford"},
                         {row.origin_id for row in provinces})
        for province in provinces:
            self.assertEqual([], validate_province(province))

    def test_permanent_content_keeps_the_same_authored_coordinate(self):
        first, second = (assemble(seed) for seed in CURATED_SEEDS[:2])
        first_monastery = first.opportunity("ruined_monastery")
        second_monastery = second.opportunity("ruined_monastery")
        self.assertIsNotNone(first_monastery)
        self.assertIsNotNone(second_monastery)
        self.assertEqual((first_monastery.x, first_monastery.y),
                         (second_monastery.x, second_monastery.y))

    def test_all_permanent_landmarks_are_fixed_across_many_runs(self):
        expected = None
        for index in range(40):
            province = assemble(f"static-landmarks-{index}")
            points = {row.definition.content_id: (row.x, row.y)
                      for row in province.landmarks}
            self.assertEqual(7, len(points))
            if expected is None:
                expected = points
            self.assertEqual(expected, points)

    def test_two_seeds_share_one_base_and_fixed_landmarks_but_not_origin(self):
        first, second = (assemble(seed) for seed in SAME_BASE_SEEDS)
        self.assertEqual("river_arc", first.layout_id)
        self.assertEqual(first.layout_id, second.layout_id)
        self.assertEqual(first.roads, second.roads)
        first_points = {row.definition.content_id: (row.x, row.y) for row in first.landmarks}
        second_points = {row.definition.content_id: (row.x, row.y) for row in second.landmarks}
        self.assertEqual(set(first_points), set(second_points))
        self.assertEqual(first_points, second_points)
        self.assertNotEqual(first.origin_id, second.origin_id)
        self.assertNotEqual(first.start_position, second.start_position)

    def test_snapshot_contract_is_json_serializable(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        json.dumps(state.snapshot(), ensure_ascii=False)
        json.dumps(state.presentation(), ensure_ascii=False)

    def test_river_arc_uses_authored_roads_spawn_and_polygon_terrain(self):
        province = assemble(CURATED_SEEDS[0])
        self.assertEqual(
            tuple(route.points for route in RIVER_ARC.route_corridors),
            province.roads,
        )
        origin = province.place(province.origin_id)
        self.assertEqual((origin.x, origin.y), province.start_position)
        self.assertTrue(all(area.polygon for area in province.terrain_areas))
        self.assertEqual("hills", rules.terrain_at(
            0.20, 0.20, province.roads, province.terrain_areas))
        self.assertEqual("land", rules.terrain_at(
            0.10, 0.85, province.roads, province.terrain_areas))
        self.assertEqual("road", rules.terrain_at(
            0.55, 0.36, province.roads, province.terrain_areas))

    def test_river_arc_assigns_every_chunk_to_a_compatible_authored_zone(self):
        zones = {row.slot_id: row for row in RIVER_ARC.zones}
        found_roles = set()
        for index in range(120):
            province = assemble(f"b4-compatible-{index}")
            if province.layout_id != RIVER_ARC.layout_id:
                continue
            for chunk in province.chunks:
                found_roles.add(chunk.definition.role)
                self.assertIn(chunk.definition.role,
                              zones[chunk.slot_id].compatible_roles)
        self.assertEqual({row.role for row in CHUNKS}, found_roles)


class KnowledgeAndTravelTests(unittest.TestCase):
    def test_projection_contains_geometry_but_no_unknown_chunk_names(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        view = state.presentation()
        self.assertEqual(8, view["province"]["chunkCount"])
        self.assertTrue(view["province"]["chunks"])
        for row in view["province"]["chunks"]:
            self.assertNotIn("name", row)
            self.assertNotIn("definitionId", row)
            self.assertNotIn("asset", row)
            self.assertNotIn("biome", row)
        self.assertEqual("mecultivate/static-world-living-jade-v1.png",
                         view["province"]["baseMap"]["asset"])
        self.assertEqual("production", view["province"]["baseMap"]["status"])
        self.assertAlmostEqual(16.0 / 9.0,
                               view["province"]["baseMap"]["aspectRatio"], places=5)
        self.assertEqual(3, len(view["province"]["baseMap"]["waterways"]))
        for waterway in view["province"]["baseMap"]["waterways"]:
            self.assertEqual({"width", "points"}, set(waterway))
            self.assertNotIn("id", waterway)
        self.assertEqual(0.03, view["visionRadius"])
        self.assertNotIn("mapTemplate", view["province"])
        self.assertNotIn("targetAsset", view["province"]["baseMap"])
        known_names = {row["name"] for row in view["zones"]}
        self.assertIn("Родная низина", known_names)
        self.assertNotIn("Колокольные холмы", known_names)

    def test_every_curated_origin_uses_the_same_whole_world_background(self):
        assets = []
        for seed in CURATED_SEEDS:
            base_map = PrototypeState(seed, province_mode=True).presentation()["province"]["baseMap"]
            self.assertEqual("production", base_map["status"])
            self.assertNotEqual("reedfall-living-ink-base.png", base_map["asset"])
            assets.append(base_map["asset"])
        self.assertEqual(["mecultivate/static-world-living-jade-v1.png"] * 3, assets)

    def test_landmark_art_does_not_leak_before_discovery(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        initial = state.presentation()
        self.assertEqual(["reed-bay.png"],
                         [row["asset"] for row in initial["landmarks"]])
        serialized = json.dumps(initial, ensure_ascii=False)
        for definition in LANDMARKS:
            if definition.content_id != "reed_bay":
                self.assertNotIn(definition.asset_filename, serialized)

        quarry = state.province.place("grey_quarry")
        state.x, state.y = quarry.x, quarry.y
        state._check_discoveries()
        landmarks = state.presentation()["landmarks"]
        self.assertEqual(["reed-bay.png", "stone-quarry.png"],
                         [row["asset"] for row in landmarks])
        self.assertEqual(["reed_bay", "grey_quarry"],
                         [row["contentId"] for row in landmarks])
        self.assertTrue(all(row["contentKind"] == "place" for row in landmarks))
        self.assertIn("grey_quarry", state.known_places)

    def test_city_and_sect_are_fixed_but_hidden_until_the_hero_knows_them(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        initial = state.presentation()
        initial_ids = {row["id"] for row in initial["places"]}
        self.assertNotIn("rivergate_city", initial_ids)
        self.assertNotIn("cloud_step_sect", initial_ids)
        self.assertNotIn("rivergate-city.png", json.dumps(initial))
        self.assertNotIn("cloud-step-sect.png", json.dumps(initial))

        state.learn_rumor("rumor_rivergate_city")
        rumored = next(row for row in state.presentation()["rumors"]
                       if row["id"] == "rumor_rivergate_city")
        self.assertFalse(rumored["resolved"])
        self.assertNotIn("rivergate_city", {row["id"] for row in state.presentation()["places"]})

        city = state.province.place("rivergate_city")
        state.x, state.y = city.x, city.y
        state._check_discoveries()
        payload = state.presentation()
        self.assertIn("rivergate_city", {row["id"] for row in payload["places"]})
        self.assertIn("rivergate-city.png", {row["asset"] for row in payload["landmarks"]})
        resolved = next(row for row in payload["rumors"]
                        if row["id"] == "rumor_rivergate_city")
        self.assertTrue(resolved["resolved"])

    def test_each_curated_origin_starts_with_its_own_map_illustration(self):
        expected = {
            CURATED_SEEDS[0]: "reed-bay.png",
            CURATED_SEEDS[1]: "stone-quarry.png",
            CURATED_SEEDS[2]: "quiet-ford.png",
        }
        for seed, asset in expected.items():
            view = PrototypeState(seed, province_mode=True).presentation()
            self.assertEqual([asset], [row["asset"] for row in view["landmarks"]])

    def test_road_projection_reveals_fragments_instead_of_the_world_network(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        initial = state.presentation()["roads"]
        self.assertTrue(initial, "the road beside home should be readable")
        self.assertLess(len(initial), len(state.map_roads))
        self.assertTrue(all(len(line) >= 2 for line in initial))

        state.explored_cells = {
            (column, row) for column in range(64) for row in range(64)
        }
        revealed = state.presentation()["roads"]
        self.assertEqual(len(state.map_roads), len(revealed))
        for world_line, view_line in zip(state.map_roads, revealed):
            self.assertEqual(world_line[0], (view_line[0]["x"], view_line[0]["y"]))
            self.assertEqual(world_line[-1], (view_line[-1]["x"], view_line[-1]["y"]))

    def test_exploration_union_only_grows_while_crossing_chunks(self):
        state = PrototypeState(CURATED_SEEDS[0], province_mode=True)
        before = len(state.explored_cells)
        target = state.province.chunks[-1]
        state.set_destination(target.x, target.y)
        state.set_paused(False)
        for _ in range(5000):
            state.advance(0.25)
            if not state.moving or state.blocked_by_event():
                if state.blocked_by_event():
                    state.dismiss_notice()
                    state.set_paused(False)
                if not state.moving:
                    break
        self.assertGreaterEqual(len(state.explored_cells), before)
        self.assertGreater(len(state.trail), 1)

    def test_each_curated_world_keeps_all_three_answer_categories_reachable(self):
        for seed in CURATED_SEEDS:
            province = assemble(seed)
            covered = {category for row in province.chunks
                       for category in row.definition.answer_categories}
            self.assertEqual(ANSWER_CATEGORIES, covered)


if __name__ == "__main__":
    unittest.main()
