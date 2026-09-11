import json
import tempfile
import unittest
from pathlib import Path

from core.ascension_incremental import (
    ACTIVITIES,
    ASCENSION_SCHEMA,
    BASE_LIFESPAN,
    PATHS,
    REALMS,
    SECONDS_PER_YEAR,
    STARTING_AGE,
    AscensionIncrementalState,
    xp_required,
)
from core.ascension import visuals
from core.ascension.balance import MAX_ACTIVITY_LEVEL
from core.ascension.resources import ATTRIBUTE_DISPLAY, RESOURCE_DISPLAY
from core.ascension.texts import DEATH_BY_REALM
from core.ascension.conditions import (
    ActivityLevel,
    All,
    AttributeAtLeast,
    HasDiscovery,
    Veiled,
)
from core.ascension.activities import CATEGORY_TABS
from core.ascension.discoveries import DISCOVERIES
from core.ascension.origins import ORIGINS, SUPPORT_ARTS, leading_support_art
from core.ascension.memories import MEMORIES
from core.ascension.techniques import MATRIX, TECHNIQUES, matrix_cell
from core.ascension.format import number, years as format_years
from core.ascension.resources import RESOURCE_IDS
from tools.ascension_balance_report import simulate
from tools.qml_lint import check_file
from core.ascension.telemetry import SessionTelemetry, read as read_telemetry
from core.ascension.texts import death_cause
from tools.ascension_session_report import summarise

try:  # PySide6 is absent on headless build agents; model tests must still run.
    from ui.ascension_bridge import AscensionBridge
    HAS_QT = True
except ImportError:  # pragma: no cover - environment dependent
    AscensionBridge = None
    HAS_QT = False


class MutableClock:
    def __init__(self, value=1000.0):
        self.value = float(value)

    def __call__(self):
        return self.value


class AscensionIncrementalTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name) / "ascension.json"
        self.clock = MutableClock()
        self.model = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)

    def tearDown(self):
        self.folder.cleanup()

    def _meet_breakthrough(self):
        contract = self.model.breakthrough_requirements()
        for row in contract["requirements"]:
            target = self.model.data["resources"] if row["id"] in self.model.data["resources"] else self.model.data["attributes"]
            target[row["id"]] = row["required"]

    def _meet_path(self, path_id):
        option = next(row for row in self.model.path_options() if row["id"] == path_id)
        reverse_labels = {
            "Тело": "body", "Ци": "qi", "Постижение": "insight", "Дух": "spirit",
            "Стойка": "horse_stance", "Караван": "caravan_guard", "Дыхание": "dawn_breath",
            "Меридианы": "meridian_cycle", "Сутры": "copy_scriptures", "Пять фаз": "five_phase_contemplation",
        }
        for row in option["requirements"]:
            key = reverse_labels[row["name"]]
            if key in self.model.data["attributes"]:
                self.model.data["attributes"][key] = row["required"]
            else:
                self.model.data["activities"][key]["level"] = int(row["required"])

    def _row(self, activity_id):
        return next(row for row in self.model.presentation()["activities"] if row["id"] == activity_id)

    # ------------------------------------------------------------- content

    def test_content_reaches_the_planned_volume(self):
        self.assertGreaterEqual(len(ACTIVITIES), 50)
        self.assertEqual(5, len(REALMS))
        self.assertEqual({"adamant_body", "jade_current", "silent_mirror"}, set(PATHS))
        self.assertTrue(all(row.effect for row in ACTIVITIES))
        self.assertEqual(3, sum(row.category == "body_path" for row in ACTIVITIES))
        self.assertEqual(3, sum(row.category == "qi_path" for row in ACTIVITIES))
        self.assertEqual(3, sum(row.category == "soul_path" for row in ACTIVITIES))
        self.assertGreaterEqual(sum(row.category == "livelihood" for row in ACTIVITIES), 10)
        self.assertGreaterEqual(sum(row.category in ("craft", "trade", "shady") for row in ACTIVITIES), 12)
        self.assertGreaterEqual(sum(row.category == "cultivation" for row in ACTIVITIES), 10)
        self.assertEqual(13, len(DISCOVERIES))
        self.assertEqual(10, len(ORIGINS))
        self.assertEqual(10, len(MEMORIES))
        self.assertEqual(7, len(TECHNIQUES))
        self.assertTrue(all(row.category in CATEGORY_TABS for row in ACTIVITIES))

    def test_every_profession_forks_instead_of_being_a_queue(self):
        forks = {
            "carry_water": ("gather_herbs", "dock_work"),
            "dock_work": ("deep_dive", "sect_labour"),
            "copy_scriptures": ("collate_chapters", "seal_reading"),
            "herb_lore": ("refine_pill", "moonlight_herbs"),
            "count_goods": ("seek_rarities", "courier_routes"),
            "read_names": ("grave_lamp", "bone_washing"),
        }
        by_id = {row.definition_id: row for row in ACTIVITIES}
        for parent, children in forks.items():
            for child in children:
                self.assertIn(child, by_id[parent].unlocks, f"{parent} должен открывать {child}")

    def test_a_new_life_shows_a_short_list_not_a_wall_of_cards(self):
        rows = self.model.presentation()["activities"]
        self.assertGreaterEqual(len(rows), 16)
        self.assertLessEqual(len(rows), 28)
        # Nothing that depends on an untouched activity or an unheard rumour.
        names = {row["id"] for row in rows}
        self.assertNotIn("herb_lore", names)
        self.assertNotIn("beast_hunt", names)
        self.assertNotIn("marrow_tempering", names)

    def test_a_clue_bar_stays_a_silhouette_until_it_is_understood(self):
        self.assertNotIn("swamp_cache", {row["id"] for row in self.model.presentation()["activities"]})
        self.model.data["rumors"]["swamp_cache"] = True
        row = self._row("swamp_cache")
        self.assertEqual("rumored", row["status"])
        self.assertIn("шест", row["unlockText"])
        self.model.data["discoveries"]["swamp_cache"] = True
        self.assertEqual("available", self._row("swamp_cache")["status"])

    def test_the_sect_yard_and_the_night_market_close_each_other(self):
        self.model.data["realmIndex"] = 1
        self.model.data["attributes"]["body"] = 60
        self.model.data["activities"]["courier_routes"]["level"] = 4
        self.model.data["activities"]["courier_routes"]["cycles"] = 5
        self.model.data["activities"]["count_goods"]["cycles"] = 5
        self.model.data["activities"]["unload_caravans"]["cycles"] = 5
        self.assertEqual("available", self._row("sect_labour")["status"])
        self.assertEqual("available", self._row("night_market")["status"])
        self.model.data["lifeFlags"]["sect_known"] = True
        self.assertEqual("locked", self._row("night_market")["status"])
        self.model.data["lifeFlags"] = {"night_market_known": True}
        self.assertEqual("locked", self._row("sect_labour")["status"])

    def test_dangerous_work_really_costs_years(self):
        self.model.data["attributes"]["body"] = 50
        self.model.data["activities"]["dock_work"]["cycles"] = 4
        self.model.data["activities"]["dock_work"]["level"] = 3
        self.assertTrue(self.model.select_activity("deep_dive")[0])
        before = self.model.age_years()
        self.clock.value += 10
        self.model.advance_to()
        diving = self.model.age_years() - before
        self.model.select_activity("dawn_breath")
        before = self.model.age_years()
        self.clock.value += 10
        self.model.advance_to()
        breathing = self.model.age_years() - before
        self.assertGreater(diving, breathing)

    def test_support_art_is_read_off_the_crafts_actually_practised(self):
        self.assertEqual("pure", self.model.support_art()[0])
        for activity_id in ("herb_lore", "refine_pill", "tend_furnace"):
            self.model.data["activities"][activity_id]["level"] = 3
        self.assertEqual("alchemy", self.model.support_art()[0])
        for activity_id in ("grind_ink", "draw_talismans", "array_stakes", "seal_reading"):
            self.model.data["activities"][activity_id]["level"] = 5
        self.assertEqual("scripts", self.model.support_art()[0])

    def test_a_craft_learned_from_the_ground_up_decides_the_doctrine(self):
        """Ученичество считается целиком, вместе с чёрной работой у входа.

        Глубокие полосы ремесла открываются уровнями нижних, а те раньше не
        засчитывались, и жизнь, прошедшая всю лекарскую ветвь, всё равно
        получала «чистую практику» — двенадцать клеток матрицы существовали
        только на бумаге.
        """
        self.model.data["activities"]["gather_herbs"]["level"] = 4
        self.model.data["activities"]["sweep_clinic"]["level"] = 2
        self.assertEqual("pure", self.model.support_art()[0], "мимоходом собранные травы — ещё не ремесло")
        self.model.data["activities"]["herb_lore"]["level"] = 3
        self.assertEqual("alchemy", self.model.support_art()[0])

    def test_the_first_levels_of_an_activity_fit_inside_a_single_life(self):
        """Почти каждые ворота игры считают уровни занятий, а не циклы.

        При кривой, где четвёртый уровень стоит больше жизни, требования путей,
        условия открытий и пороги качества становятся недостижимы — игра молча
        схлопывается до одной ветви.
        """
        definition = self.model.activity_by_id["gather_herbs"]
        cycles = sum(xp_required(level) for level in range(4))
        life_seconds = BASE_LIFESPAN * SECONDS_PER_YEAR
        self.assertLess(cycles * definition.base_seconds, life_seconds,
                        "четвёртый уровень занятия должен браться за одну жизнь")

    def test_the_grave_branch_pays_for_itself_without_the_physician(self):
        """Ветвь Инь не должна зависеть от сырья, которое родится только у лекаря."""
        for activity_id in ("graveyard_watch", "read_names", "grave_lamp",
                            "listen_silence", "bone_washing"):
            costs = self.model.activity_by_id[activity_id].costs
            self.assertNotIn("herbs", costs, f"{activity_id} требует трав со стороны")

    def test_known_but_unreached_fates_are_shown_as_silhouettes(self):
        """Карта судеб — двигатель следующей серии жизней.

        Показывается только то, о чём душа уже что-то знает, и у недостигнутого
        не видно ни силы, ни слабости: иначе это не цель, а справочник.
        """
        self.assertEqual([], self.model.fates(), "неизвестный путь ничего не обещает")
        self.model.data["discoveredPaths"] = ["jade_current"]
        self.model.data["attainedCells"] = ["jade_pure"]
        rows = {row["id"]: row for row in self.model.fates()}
        self.assertTrue(rows["jade_pure"]["reached"])
        self.assertNotEqual("…", rows["jade_pure"]["strength"])
        unreached = [row for row in rows.values() if not row["reached"]]
        self.assertGreaterEqual(len(unreached), 3)
        self.assertTrue(all(row["strength"] == "…" and row["hint"] for row in unreached))

    def test_a_hybrid_is_assembled_from_three_separate_clues(self):
        self.model.data["pathId"] = "adamant_body"
        self.model.data["resources"]["fragments"] = 9
        for clue in ("thunder_talisman", "hidden_line"):
            self.model.data["discoveries"][clue] = True
            self.assertEqual("adamant_scripture", self.model.technique_options()["targetId"])
        chain = next(row for row in self.model.hybrid_clues() if row["id"] == "thunder_sacred_body")
        self.assertEqual((2, 3), (chain["found"], chain["total"]))
        self.assertIn("…", chain["clueNames"])
        self.model.data["discoveries"]["storm_stance"] = True
        self.assertEqual("thunder_sacred_body", self.model.technique_options()["targetId"])
        self.assertTrue(self.model.restore_technique()[0])
        self.assertIn("thunder_sacred_body", self.model.data["attainedTechniques"])

    def test_a_mastered_activity_stops_asking_for_attention(self):
        state = self.model.data["activities"]["carry_water"]
        state["level"] = MAX_ACTIVITY_LEVEL
        state["xp"] = 0.0
        self.model.select_activity("carry_water")
        self.clock.value += 400
        self.model.advance_to()
        self.assertEqual(MAX_ACTIVITY_LEVEL, int(state["level"]))
        self.assertEqual(0.0, float(state["xp"]), "освоенное занятие больше не копит опыт")
        row = next(r for r in self.model.presentation()["activities"] if r["id"] == "carry_water")
        self.assertTrue(row["mastered"])
        self.assertGreater(self.model.attribute("body"), 0, "но работать оно не перестаёт")

    def test_every_player_facing_string_keeps_one_vocabulary(self):
        """Текст — часть механики.

        Игрок читает «ступень» и «уровень» как разные вещи, а характеристику со
        строчной буквы — как обычное слово. Проверка держит словарь, регистр,
        типографику и отсутствие английских остатков во всём, что видно в окне.
        """
        from tools.ascension_text_report import problems

        found = problems()
        report = "\n".join(f"{path}:{number} — {reason}: {text[:70]}"
                            for path, number, reason, text in found[:10])
        self.assertEqual([], found, "\n" + report)

    def test_a_rumour_and_its_understanding_never_repeat_each_other(self):
        seen = set()
        for definition in DISCOVERIES:
            self.assertNotEqual(definition.rumor_text, definition.understood_text)
            for text in (definition.rumor_text, definition.understood_text):
                self.assertNotIn(text, seen, f"повтор текста в {definition.definition_id}")
                seen.add(text)

    def test_counter_names_cannot_be_mistaken_for_one_another(self):
        """«Дух. камни» рядом с характеристикой «Дух» — это две разные вещи."""
        attributes = [name for _, name in ATTRIBUTE_DISPLAY]
        for _, name in RESOURCE_DISPLAY:
            for attribute in attributes:
                self.assertFalse(name.startswith(attribute + "."),
                                 f"счётчик «{name}» читается как характеристика «{attribute}»")

    def test_a_life_left_on_purpose_is_not_written_up_as_a_death(self):
        self.model.data["realmIndex"] = 2
        self.model.data["daoPoints"] = 0
        summary = self.model._life_summary(4)
        self.assertNotIn(summary["cause"], DEATH_BY_REALM.values())
        self.assertIn("Основание", summary["cause"])

    def test_every_cell_of_the_matrix_looks_like_itself(self):
        """Двенадцать обещаний — двенадцать разных картинок.

        Форму печати задаёт путь, знак и цвет — ремесло. Пока картинка зависела
        только от пути, Кровавая печь и Пять кругов Нефрита выглядели одинаково,
        и выбор ремесла не был виден вообще.
        """
        from core.ascension.paths import PATHS as PATH_ROWS
        from core.ascension.techniques import MATRIX
        from core.ascension.visuals import scene

        seen = {}
        for (path_id, column), cell in MATRIX.items():
            look = scene(path_id, 3, 40.0, 90.0, 16.0, False, cell.definition_id)
            signature = (PATH_ROWS[path_id]["sigil"], look["craftMark"], look["sigilTone"],
                         look["auraSecondary"], look["auraBreath"], look["auraDrift"])
            self.assertNotIn(signature, seen,
                             f"{cell.name} неотличима от {seen.get(signature, '')}")
            seen[signature] = cell.name
            if column == "pure":
                self.assertEqual("", look["craftMark"], "чистая практика ничего не дорисовывает")
            else:
                self.assertTrue(look["craftMark"], f"{cell.name} без знака ремесла")
        self.assertEqual(12, len(seen))

    def test_sound_is_the_one_setting_that_survives_a_life(self):
        """Пауза не сохраняется намеренно, а звук обязан.

        Выключив колокольчик однажды, игрок не должен выключать его в каждой
        следующей жизни и при каждом запуске.
        """
        self.assertTrue(self.model.sound_enabled())
        self.model.toggle_sound()
        self.model.data["realmIndex"] = 1
        self.model.data["dead"] = True
        self.model.reincarnate()
        self.assertFalse(self.model.sound_enabled(), "перерождение не выключает настройку")
        reloaded = AscensionIncrementalState(self.path, clock=self.clock)
        self.assertFalse(reloaded.sound_enabled(), "перезапуск не выключает настройку")

    def test_the_four_sounds_exist_and_are_short(self):
        """Звук — подтверждение события, а не музыка."""
        import wave
        from tools.ascension_sounds import SOUNDS

        folder = Path(__file__).resolve().parent.parent / "ui" / "assets" / "ascension" / "sounds"
        for name in SOUNDS:
            path = folder / f"{name}.wav"
            self.assertTrue(path.exists(), f"нет файла {name}.wav")
            with wave.open(str(path)) as handle:
                seconds = handle.getnframes() / handle.getframerate()
            self.assertLess(seconds, 4.0, f"{name} звучит слишком долго")
            self.assertGreater(seconds, .2, f"{name} слишком короткий, чтобы его услышали")

    def test_the_forecast_says_where_the_current_activity_leads(self):
        """Правая половина окна не повторяет полосу, а отвечает на другой вопрос.

        Занятие показывает не только выработку за цикл, но и срок: закроется ли
        требование до смерти — или это занятие туда вообще не ведёт.
        """
        self.model.select_activity("horse_stance")
        rows = {row["id"]: row for row in self.model.breakthrough_forecast()}
        self.assertTrue(rows["body"]["feeds"], "стойка растит Тело")
        self.assertTrue(rows["body"]["etaText"].startswith("≈"), rows["body"]["etaText"])
        self.assertFalse(rows["qi"]["feeds"], "стойка не даёт Ци")
        self.assertEqual("это занятие сюда не идёт", rows["qi"]["etaText"])
        self.model.select_activity("dawn_breath")
        rows = {row["id"]: row for row in self.model.breakthrough_forecast()}
        self.assertTrue(rows["qi"]["feeds"])
        self.assertFalse(rows["body"]["feeds"])

    def test_a_return_after_closed_time_is_explained(self):
        """Закрытое время досчитывалось молча.

        Игра доигрывает до суток без игрока; вернувшись, он видел постаревшего
        героя, а иногда экран смерти, и ни слова о том, что произошло.
        """
        self.model.select_activity("horse_stance")
        self.clock.value += 40
        self.model.advance_to()
        self.model.save()
        self.clock.value += 3600
        returned = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        report = returned.offline_report
        self.assertTrue(report, "возвращение должно быть объяснено")
        self.assertIn("ч", report["hoursText"])
        self.assertTrue(report["yearsText"])
        self.assertTrue(any("Тело" in row for row in report["grown"]), report["grown"])

    def test_a_short_absence_says_nothing(self):
        """Отошёл на минуту — карточка не появляется: это не событие."""
        self.model.save()
        self.clock.value += 20
        returned = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        self.assertEqual({}, returned.offline_report)

    def test_origins_are_earned_by_living_and_carried_into_the_next_life(self):
        self.assertEqual(["pauper"], self.model.data["unlockedOrigins"])
        self.assertFalse(self.model.select_next_origin("temple_scribe")[0])
        self.model.data["activities"]["copy_scriptures"]["level"] = 6
        events = []
        self.model._refresh_origins(events)
        self.assertIn("temple_scribe", self.model.data["unlockedOrigins"])
        self.assertTrue(any(row["type"] == "origin" for row in events))
        self.assertTrue(self.model.select_next_origin("temple_scribe")[0])
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 4
        self.model.data["dead"] = True
        self.assertTrue(self.model.reincarnate()[0])
        self.assertEqual("temple_scribe", self.model.data["originId"])
        self.assertIn("temple_scribe", self.model.data["unlockedOrigins"])
        self.assertEqual(2, self.model.data["activities"]["copy_scriptures"]["level"])
        # The scribe's weakness follows him for the whole life.
        self.assertAlmostEqual(-.15, self.model._origin_modifier("body_gain"))

    def test_origin_weakness_actually_slows_the_matching_attribute(self):
        plain = self.model._yield_multiplier(self.model.activity_by_id["horse_stance"], "body")
        self.model.data["originId"] = "herbalist_grandchild"
        weakened = self.model._yield_multiplier(self.model.activity_by_id["horse_stance"], "body")
        self.assertLess(weakened, plain)

    def test_activity_graph_points_at_existing_definitions(self):
        known = {row.definition_id for row in ACTIVITIES}
        for definition in ACTIVITIES:
            for target in definition.unlocks:
                self.assertIn(target, known, f"{definition.definition_id} открывает несуществующий узел {target}")

    def test_every_produced_resource_has_a_named_source(self):
        produced = {key for row in ACTIVITIES for key in row.gains if key in RESOURCE_IDS}
        for key in produced:
            hint = self.model.presentation()
            self.assertTrue(any(key in row.gains for row in ACTIVITIES), key)
        self.assertIn("copper", produced)
        self.assertIn("herbs", produced)

    # ------------------------------------------------------------- core loop

    def test_only_selected_bar_advances(self):
        self.assertTrue(self.model.select_activity("dawn_breath")[0])
        self.clock.value += 30
        self.model.advance_to()
        self.assertGreater(self.model.data["activities"]["dawn_breath"]["cycles"], 0)
        self.assertEqual(0, self.model.data["activities"]["carry_water"]["cycles"])
        qi_before = self.model.data["attributes"]["qi"]
        self.assertTrue(self.model.select_activity("carry_water")[0])
        self.clock.value += 20
        self.model.advance_to()
        self.assertGreater(self.model.data["activities"]["carry_water"]["cycles"], 0)
        self.assertEqual(qi_before, self.model.data["attributes"]["qi"])

    def test_age_advances_and_death_stops_activity_forever_until_rebirth(self):
        self.model.select_activity("dawn_breath")
        seconds_to_death = BASE_LIFESPAN - STARTING_AGE
        self.clock.value += seconds_to_death + 50
        events = self.model.advance_to()
        self.assertTrue(self.model.data["dead"])
        self.assertAlmostEqual(BASE_LIFESPAN, self.model.age_years())
        self.assertTrue(any(row["type"] == "death" for row in events))
        cycles = self.model.data["activities"]["dawn_breath"]["cycles"]
        self.clock.value += 500
        self.model.advance_to()
        self.assertEqual(cycles, self.model.data["activities"]["dawn_breath"]["cycles"])

    def test_realm_path_and_legacy_extend_lifespan(self):
        base = self.model.lifespan_years()
        self.model.data["realmIndex"] = 2
        realm_life = self.model.lifespan_years()
        self.assertGreater(realm_life, base)
        self.model.data["pathId"] = "adamant_body"
        self.assertEqual(realm_life + 18, self.model.lifespan_years())
        self.model.data["metaUpgrades"]["borrowed_years"] = 2
        self.assertEqual(realm_life + 28, self.model.lifespan_years())

    def test_offline_progress_stops_at_one_death_and_does_not_auto_rebirth(self):
        self.model.select_activity("dawn_breath")
        self.model.save()
        self.clock.value += 1000
        loaded = AscensionIncrementalState(self.path, clock=self.clock, offline_cap_seconds=2000, seconds_per_year=1)
        self.assertTrue(loaded.data["dead"])
        self.assertEqual(0, loaded.data["rebirths"])
        self.assertAlmostEqual(BASE_LIFESPAN, loaded.age_years())

    # ------------------------------------------------------------------ pause

    def test_pause_freezes_age_and_progress_without_losing_the_cycle(self):
        self.model.select_activity("dawn_breath")
        self.clock.value += 4
        self.model.advance_to()
        age = self.model.age_years()
        progress = self.model.data["activeProgressSeconds"]
        self.assertGreater(progress, 0)
        self.model.set_paused(True)
        self.clock.value += 300
        self.model.advance_to()
        self.assertAlmostEqual(age, self.model.age_years(), places=6)
        self.assertAlmostEqual(progress, self.model.data["activeProgressSeconds"], places=6)
        self.assertEqual(0.0, self.model.data["resources"]["copper"])
        self.model.set_paused(False)
        self.clock.value += 10
        self.model.advance_to()
        self.assertGreater(self.model.age_years(), age)

    def test_pause_is_never_persisted(self):
        self.model.set_paused(True)
        self.model.save()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertNotIn("paused", payload)
        reloaded = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        self.assertFalse(reloaded.paused)

    # ------------------------------------------------------- activity states

    def test_blocked_activity_explains_itself_and_recovers(self):
        self.model.data["realmIndex"] = 1
        self.model.data["attributes"]["insight"] = 40
        self.model.data["resources"]["copper"] = 200
        self.model.data["resources"]["herbs"] = 0
        self.assertTrue(self.model.select_activity("brew_decoction")[0])
        self.clock.value += 40
        self.model.advance_to()
        row = self._row("brew_decoction")
        self.assertEqual("blocked", row["status"])
        self.assertIn("ТРАВ", row["blockedText"].upper())
        self.assertIn("тростник", row["resourceSources"].lower())
        self.assertLessEqual(self.model.data["activeProgressSeconds"], self.model.activity_by_id["brew_decoction"].base_seconds + 1e-6)
        self.model.data["resources"]["herbs"] = 10
        self.clock.value += 10
        self.model.advance_to()
        self.assertEqual("available", self._row("brew_decoction")["status"])
        self.assertGreater(self.model.data["activities"]["brew_decoction"]["cycles"], 0)

    def test_locked_activity_lists_its_unmet_parts(self):
        row = self._row("caravan_guard")
        self.assertEqual("locked", row["status"])
        self.assertTrue(row["unlockParts"])
        self.assertFalse(all(part["ready"] for part in row["unlockParts"]))
        self.assertIn("Тело", row["unlockText"])

    # ---------------------------------------------------------- условия

    def test_condition_report_lists_every_part(self):
        condition = All(ActivityLevel("dawn_breath", 3), AttributeAtLeast("qi", 50))
        report = condition.report(self.model)
        self.assertFalse(report.satisfied)
        self.assertEqual(2, len(report.parts))
        self.model.data["activities"]["dawn_breath"]["level"] = 3
        self.model.data["attributes"]["qi"] = 50
        self.assertTrue(condition.report(self.model).satisfied)

    def test_veiled_condition_hides_numbers_until_the_clue_is_found(self):
        condition = Veiled(AttributeAtLeast("qi", 40), "hidden_line", "что-то в третьей строке")
        report = condition.report(self.model)
        self.assertTrue(report.parts[0].hidden)
        self.assertIn("…", report.parts[0].text())
        self.model.data["discoveries"]["hidden_line"] = True
        self.assertFalse(condition.report(self.model).parts[0].hidden)
        self.assertTrue(HasDiscovery("hidden_line").evaluate(self.model))

    # ------------------------------------------------------------- открытия

    def test_discovery_chain_is_deterministic_and_grants_its_bonus(self):
        definition = next(row for row in DISCOVERIES if row.definition_id == "herb_apprentice")
        self.model.data["activities"]["gather_herbs"]["cycles"] = 40
        events = []
        self.model._refresh_discoveries(events)
        self.assertTrue(self.model.data["rumors"]["herb_apprentice"])
        self.assertFalse(self.model.data["discoveries"].get("herb_apprentice"))
        self.assertTrue(any(row["type"] == "rumor" for row in events))
        codex = {row["id"]: row for row in self.model.codex_entries()}
        self.assertEqual("rumor", codex["herb_apprentice"]["level"])
        self.assertEqual("…", codex["herb_apprentice"]["conditionText"])
        self.model.data["activities"]["gather_herbs"]["level"] = 4
        self.model.data["attributes"]["insight"] = 10
        events = []
        self.model._refresh_discoveries(events)
        self.assertTrue(self.model.data["discoveries"]["herb_apprentice"])
        self.assertTrue(any(row["type"] == "discovery" for row in events))
        self.assertAlmostEqual(definition.bonuses["herbs_yield"], self.model._discovery_bonus("herbs_yield"))
        # Repeating the check must not fire the same discovery twice.
        events = []
        self.model._refresh_discoveries(events)
        self.assertEqual([], events)

    def test_codex_survives_death_as_knowledge_not_power(self):
        self.model.data["discoveries"]["hidden_line"] = True
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 4
        self.model.data["dead"] = True
        self.assertTrue(self.model.reincarnate()[0])
        self.assertEqual({}, self.model.data["discoveries"])
        self.assertEqual("understood", self.model.data["codex"]["hidden_line"])
        self.assertEqual("understood", {row["id"]: row for row in self.model.codex_entries()}["hidden_line"]["level"])
        self.assertEqual(0.0, self.model._discovery_bonus("cultivation_speed"))

    # -------------------------------------------------------- матрица и техника

    def test_matrix_covers_all_twelve_cells_with_a_named_price(self):
        self.assertEqual(12, len(MATRIX))
        names, foundations = set(), set()
        for (path_id, column), cell in MATRIX.items():
            self.assertIn(path_id, PATHS)
            self.assertTrue(cell.strength and cell.weakness, cell.definition_id)
            self.assertEqual(3, len(cell.foundation))
            names.add(cell.name)
            foundations.update(cell.foundation)
        self.assertEqual(12, len(names))
        self.assertEqual(36, len(foundations))

    def test_trade_changes_no_doctrine_but_beast_essence_feeds_the_furnace(self):
        self.assertEqual(matrix_cell("adamant_body", "pure"), matrix_cell("adamant_body", "trade"))
        self.assertEqual(matrix_cell("adamant_body", "alchemy"), matrix_cell("adamant_body", "beast"))

    def test_doctrine_is_decided_at_the_foundation_and_then_fixed(self):
        self.model.data["realmIndex"] = 1
        self.model.data["sublevel"] = 9
        for activity_id in ("herb_lore", "refine_pill", "tend_furnace"):
            self.model.data["activities"][activity_id]["level"] = 4
        self._meet_breakthrough()
        self._meet_path("jade_current")
        self.assertTrue(self.model.select_path("jade_current")[0])
        self.assertTrue(self.model.attempt_breakthrough()[0])
        self.assertEqual("jade_cauldron", self.model.data["matrixCellId"])
        self.assertIn("Котла", self.model.data["attainments"]["foundation"]["name"])
        # Learning a different craft afterwards must not rewrite this life.
        for activity_id in ("grind_ink", "draw_talismans", "array_stakes", "seal_reading"):
            self.model.data["activities"][activity_id]["level"] = 9
        self.assertEqual("jade_cauldron", self.model.cell().definition_id)

    def test_the_torn_treatise_cannot_carry_a_nascent_soul(self):
        self.model.data["pathId"] = "jade_current"
        self.model.data["realmIndex"] = 3
        self.model.data["sublevel"] = 9
        self._meet_breakthrough()
        contract = self.model.breakthrough_requirements()
        self.assertTrue(contract["cappedByTechnique"])
        self.assertFalse(contract["ready"])
        self.assertIn("Золотое ядро", contract["capText"])
        self.assertFalse(self.model.attempt_breakthrough()[0])
        self.model.data["resources"]["fragments"] = 5
        self.assertTrue(self.model.restore_technique()[0])
        self.assertEqual("jade_scripture", self.model.data["techniqueId"])
        self.assertEqual(0, self.model.data["resources"]["fragments"])
        self._meet_breakthrough()
        self.assertFalse(self.model.breakthrough_requirements()["cappedByTechnique"])
        self.assertTrue(self.model.attempt_breakthrough()[0])
        self.assertEqual(4, self.model.data["realmIndex"])

    def test_an_understood_hybrid_is_recovered_instead_of_the_family_scripture(self):
        self.model.data["pathId"] = "adamant_body"
        self.model.data["resources"]["fragments"] = 9
        self.assertEqual("adamant_scripture", self.model.technique_options()["targetId"])
        self.model.data["discoveries"]["reed_song"] = True
        self.assertEqual("adamant_scripture", self.model.technique_options()["targetId"],
                         "одной улики мало: вывод собирается из нескольких")
        self.model.data["discoveries"]["swamp_cache"] = True
        self.assertEqual("reed_meridian", self.model.technique_options()["targetId"])
        self.assertTrue(self.model.restore_technique()[0])
        self.assertEqual(3, self.model.technique().realm_cap)
        self.assertGreater(self.model.lifespan_years(), 72 + 18)

    # ------------------------------------------------- подготовка прорыва

    def test_aids_change_the_contract_and_are_spent_on_the_way_through(self):
        self.model.data["pathId"] = "silent_mirror"
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 9
        self.model.data["resources"]["pills"] = 2
        self.model.data["resources"]["talismans"] = 1
        before = {row["id"]: row["required"] for row in self.model.breakthrough_requirements()["requirements"]}
        self.assertTrue(self.model.toggle_aid("pill")[0])
        after = {row["id"]: row["required"] for row in self.model.breakthrough_requirements()["requirements"]}
        self.assertLess(after["qi"], before["qi"])
        self.assertTrue(self.model.toggle_aid("talisman")[0])
        with_talisman = {row["id"]: row["required"] for row in self.model.breakthrough_requirements()["requirements"]}
        self.assertIn(0.0, with_talisman.values())
        self.assertFalse(self.model.toggle_aid("formation")[0])
        self._meet_breakthrough()
        self.assertTrue(self.model.attempt_breakthrough()[0])
        self.assertEqual(1, self.model.data["resources"]["pills"])
        self.assertEqual(0, self.model.data["resources"]["talismans"])
        self.assertEqual([], self.model.data["preparedAids"])
        self.assertTrue(self.model.data["lifeFlags"]["used_pills"])

    def test_blood_buys_quality_and_charges_it_back_at_the_core(self):
        self.model.data["pathId"] = "adamant_body"
        self.model.data["matrixCellId"] = "adamant_pure"
        self.model.data["techniqueId"] = "adamant_scripture"
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 9
        plain_foundation = self.model._path_quality(2)
        plain_core = self.model._path_quality(3)
        self.model.data["resources"]["beast_blood"] = 3
        self.assertTrue(self.model.toggle_aid("blood")[0])
        self.assertEqual(plain_foundation + 1, self.model._path_quality(2))
        self.assertEqual(plain_core, self.model._path_quality(3))

    def test_a_major_breakthrough_never_takes_more_than_two_aids(self):
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 9
        for key, amount in (("pills", 3), ("talismans", 3), ("spirit_stones", 9), ("beast_blood", 9)):
            self.model.data["resources"][key] = amount
        self.assertTrue(self.model.toggle_aid("pill")[0])
        self.assertTrue(self.model.toggle_aid("formation")[0])
        self.assertFalse(self.model.toggle_aid("blood")[0])
        self.assertTrue(self.model.toggle_aid("pill")[0])
        self.assertTrue(self.model.toggle_aid("blood")[0])

    def test_aids_are_only_prepared_for_a_major_breakthrough(self):
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 4
        self.model.data["resources"]["pills"] = 2
        self.assertFalse(self.model.toggle_aid("pill")[0])

    # ------------------------------------------------------------ память

    def test_only_what_a_life_did_can_be_remembered(self):
        options = {row["id"]: row for row in self.model.memory_options()}
        self.assertTrue(options["death_calm"]["available"])
        self.assertFalse(options["herb_knowledge"]["available"])
        self.assertFalse(self.model.toggle_memory("herb_knowledge")[0])
        self.model.data["activities"]["herb_lore"]["level"] = 2
        self.assertTrue(self.model.toggle_memory("herb_knowledge")[0])
        self.assertEqual(1, self.model.memory_slots())
        self.assertFalse(self.model.toggle_memory("death_calm")[0])
        self.model.data["metaUpgrades"]["second_memory"] = 1
        self.assertEqual(2, self.model.memory_slots())
        self.assertTrue(self.model.toggle_memory("death_calm")[0])

    def test_memories_are_applied_to_the_next_life(self):
        self.model.data["activities"]["gather_herbs"]["level"] = 3
        self.assertTrue(self.model.toggle_memory("herb_knowledge")[0])
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 3
        self.model.data["dead"] = True
        self.assertTrue(self.model.reincarnate()[0])
        self.assertEqual(2, self.model.data["activities"]["herb_lore"]["level"])
        self.assertEqual(["herb_knowledge"], self.model.data["nextMemories"])

    def test_a_kept_rumor_survives_death(self):
        self.model.data["rumors"]["herb_apprentice"] = True
        self.model.data["activities"]["gather_herbs"]["level"] = 1
        self.assertTrue(self.model.toggle_memory("kept_rumor")[0])
        self.model.data["realmIndex"] = 2
        self.model.data["dead"] = True
        self.assertTrue(self.model.reincarnate()[0])
        self.assertTrue(self.model.data["rumors"]["herb_apprentice"])

    # ------------------------------------------------------------- Дао

    def test_dao_pays_for_a_doctrine_only_the_first_time(self):
        self.model.data["realmIndex"] = 2
        self.model.data["pathId"] = "jade_current"
        self.model.data["matrixCellId"] = "jade_pure"
        self.model.data["attainments"]["foundation"] = {"quality": 2, "name": "Нефритовое основание"}
        first = self.model.dao_breakdown(voluntary=False)["firsts"]
        self.model.data["knownMilestones"] = self.model.dao_breakdown()["milestones"]
        repeat = self.model.dao_breakdown(voluntary=False)["firsts"]
        self.assertGreater(first, repeat)

    def test_the_empty_pill_can_devour_its_own_foundation_once(self):
        self.model.data["pathId"] = "silent_mirror"
        self.model.data["techniqueId"] = "empty_pill"
        self.assertFalse(self.model.devour_attainment()[0])
        self.model.data["attainments"]["foundation"] = {"quality": 2, "name": "Зеркальное основание"}
        insight = self.model.attribute("insight")
        self.assertTrue(self.model.devour_attainment()[0])
        self.assertGreater(self.model.attribute("insight"), insight)
        self.assertFalse(self.model.devour_attainment()[0])

    # --------------------------------------------------------- телеметрия

    def test_telemetry_records_decisions_and_where_the_time_went(self):
        log = Path(self.folder.name) / "tele.jsonl"
        model = AscensionIncrementalState(
            Path(self.folder.name) / "t.json", clock=self.clock, seconds_per_year=1,
            telemetry=SessionTelemetry(log, clock=self.clock))
        model.select_activity("dawn_breath")
        self.clock.value += 20
        model.advance_to()
        model.select_activity("carry_water")
        self.clock.value += 40
        model.advance_to()
        model.telemetry.flush()

        rows = read_telemetry(log)
        kinds = [row["kind"] for row in rows]
        self.assertIn("session_start", kinds)
        self.assertEqual(2, sum(1 for row in rows if row.get("decision")))
        spans = [row for row in rows if row["kind"] == "spans"]
        self.assertTrue(spans)
        states = {span["state"] for row in spans for span in row["spans"]}
        self.assertIn("running", states)

    def test_report_measures_the_gap_between_decisions(self):
        log = Path(self.folder.name) / "gap.jsonl"
        telemetry = SessionTelemetry(log, clock=self.clock)
        telemetry.event("activity", id="carry_water")
        self.clock.value += 60
        telemetry.event("activity", id="dawn_breath")
        self.clock.value += 1200            # двадцать минут без единого решения
        telemetry.event("breakthrough", realm=1)
        telemetry.spend(1260, "running", "dawn_breath")
        telemetry.flush()

        data = summarise(read_telemetry(log))
        self.assertEqual(3, len(data["decisions"]))
        longest = max(row[0] for row in data["gaps"])
        self.assertAlmostEqual(1200, longest, delta=1)
        self.assertEqual(1, len([row for row in data["gaps"] if row[0] > 15 * 60]))

    def test_a_paused_game_is_recorded_as_paused_not_as_progress(self):
        log = Path(self.folder.name) / "pause.jsonl"
        model = AscensionIncrementalState(
            Path(self.folder.name) / "p.json", clock=self.clock, seconds_per_year=1,
            telemetry=SessionTelemetry(log, clock=self.clock))
        model.select_activity("dawn_breath")
        model.set_paused(True)
        self.clock.value += 30
        model.advance_to()
        model.telemetry.flush()
        spans = {span["state"]: span["seconds"]
                 for row in read_telemetry(log) if row["kind"] == "spans" for span in row["spans"]}
        self.assertGreaterEqual(spans.get("paused", 0), 29)
        self.assertEqual(0, spans.get("running", 0))

    def test_the_model_stays_pure_without_telemetry(self):
        """Секте понадобится много таких объектов сразу — они не должны писать в файлы."""
        self.assertFalse(self.model.telemetry.enabled)
        before = set(Path(self.folder.name).iterdir())
        self.model.select_activity("dawn_breath")
        self.clock.value += 10
        self.model.advance_to()
        self.assertEqual(before, set(Path(self.folder.name).iterdir()))

    # ------------------------------------------------------ тексты смерти

    def test_death_speaks_differently_depending_on_the_life(self):
        causes = {death_cause(realm, lifespan=100, age=99) for realm in range(5)}
        self.assertEqual(5, len(causes))
        self.assertNotEqual(death_cause(4, lifespan=100, age=99),
                            death_cause(4, "adamant_ghost", lifespan=100, age=99))
        self.assertNotEqual(death_cause(3, lifespan=100, age=99),
                            death_cause(3, technique_id="reed_meridian", lifespan=100, age=99))
        # Ранняя смерть — отдельная история, не про царство.
        self.assertEqual(death_cause(0, lifespan=100, age=20), death_cause(3, lifespan=100, age=20))

    # ------------------------------------------------------------ форматы

    def test_numbers_never_show_a_long_fractional_tail(self):
        self.assertEqual("19", number(18.868))
        self.assertEqual("245", number(245.4))
        self.assertEqual("1000", number(999.7))
        self.assertEqual("12.3K", number(12345))
        self.assertEqual("1.23M", number(1234567))
        self.assertEqual("0.24", number(0.24))
        self.assertEqual("0", number(0))
        self.assertEqual("72", format_years(71.6))

    def test_condition_text_uses_the_shared_formatter(self):
        self.model.data["attributes"]["body"] = 18.8683
        report = AttributeAtLeast("body", 40).report(self.model)
        self.assertIn("19/40", report.parts[0].text())
        self.assertNotIn("18.868", report.parts[0].text())

    def test_every_counter_has_an_ink_glyph(self):
        state = self.model.presentation()
        for row in state["resources"] + state["attributes"]:
            self.assertTrue(row["glyph"], row["id"])

    # ------------------------------------------------------------- сброс

    def test_reset_erases_dao_legacies_chronicle_and_codex(self):
        self.model.data["daoPoints"] = 40
        self.model.data["rebirths"] = 5
        self.model.data["metaUpgrades"]["meridian_memory"] = 3
        self.model.data["codex"]["hidden_line"] = "understood"
        self.model.data["chronicle"] = [{"life": 1}]
        self.model.data["realmIndex"] = 3
        self.model.set_paused(True)
        self.assertTrue(self.model.reset_game()[0])
        self.assertEqual(0, self.model.data["daoPoints"])
        self.assertEqual(0, self.model.data["rebirths"])
        self.assertEqual(0, self.model.data["metaUpgrades"]["meridian_memory"])
        self.assertEqual({}, self.model.data["codex"])
        self.assertEqual([], self.model.data["chronicle"])
        self.assertEqual(0, self.model.data["realmIndex"])
        self.assertFalse(self.model.paused)
        reloaded = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        self.assertEqual(0, reloaded.data["daoPoints"])

    # ------------------------------------------------------------- визуал

    def test_portrait_key_changes_with_age_and_falls_back_to_shipped_art(self):
        young = self.model.visual_scene()
        self.assertEqual("young", young["ageStage"])
        self.assertTrue(young["portraitCandidates"][-1].endswith("cultivator-mortal.png"))
        self.model.data["ageElapsedSeconds"] = (self.model.lifespan_years() - STARTING_AGE) * .95 * self.model.seconds_per_year
        old = self.model.visual_scene()
        self.assertEqual("ancient", old["ageStage"])
        self.assertGreater(old["ageTone"], young["ageTone"])

    def test_long_lived_cultivator_ages_more_slowly_on_screen(self):
        self.model.data["ageElapsedSeconds"] = 24 * self.model.seconds_per_year
        mortal = self.model.visual_scene()["ageStage"]
        self.model.data["realmIndex"] = 3
        self.model.data["pathId"] = "adamant_body"
        immortal = self.model.visual_scene()["ageStage"]
        self.assertEqual("late", mortal)
        self.assertEqual("young", immortal)

    def test_core_sigil_appears_only_from_golden_core(self):
        self.model.data["pathId"] = "jade_current"
        self.model.data["realmIndex"] = 2
        self.assertEqual("", self.model.visual_scene()["coreSigil"])
        self.model.data["realmIndex"] = 3
        self.assertEqual("rings", self.model.visual_scene()["coreSigil"])
        self.assertEqual("#428176", self.model.visual_scene()["auraPrimary"])

    def test_death_switches_the_scene_to_monochrome(self):
        self.assertFalse(self.model.visual_scene()["monochrome"])
        self.model.data["dead"] = True
        self.assertTrue(self.model.visual_scene()["monochrome"])

    # ------------------------------------------------------------ пути/прорыв

    def test_path_is_earned_selected_at_foundation_and_locks_other_practices(self):
        self.model.data["realmIndex"] = 1
        self.model.data["sublevel"] = 9
        self._meet_breakthrough()
        self.assertTrue(self.model.breakthrough_requirements()["needsPath"])
        self.assertFalse(self.model.select_path("silent_mirror")[0])
        self._meet_path("silent_mirror")
        self.assertTrue(self.model.select_path("silent_mirror")[0])
        self.assertTrue(self.model.attempt_breakthrough()[0])
        self.assertEqual("silent_mirror", self.model.data["pathId"])
        self.assertEqual(2, self.model.data["realmIndex"])
        self.assertIn("foundation", self.model.data["attainments"])
        self.assertTrue(self.model.select_activity("mirror_meditation")[0])
        self.assertFalse(self.model.select_activity("marrow_tempering")[0])

    def test_each_path_produces_distinct_foundation_core_and_nascent_soul(self):
        outcomes = set()
        for path_id in PATHS:
            model = AscensionIncrementalState(Path(self.folder.name) / f"{path_id}.json", clock=self.clock, seconds_per_year=1000)
            model.data["pathId"] = path_id
            # A Nascent Soul needs a recovered technique; the Torn Treatise stops
            # one realm short by design.
            model.data["techniqueId"] = {"adamant_body": "adamant_scripture", "jade_current": "jade_scripture", "silent_mirror": "mirror_scripture"}[path_id]
            for activity_id in ("horse_stance", "caravan_guard", "dawn_breath", "meridian_cycle", "copy_scriptures", "five_phase_contemplation"):
                model.data["activities"][activity_id]["level"] = 30
            for target_realm, key in ((2, "foundation"), (3, "core"), (4, "soul")):
                model.data["realmIndex"] = target_realm - 1
                model.data["sublevel"] = 9
                contract = model.breakthrough_requirements()
                for row in contract["requirements"]:
                    pool = model.data["resources"] if row["id"] in model.data["resources"] else model.data["attributes"]
                    pool[row["id"]] = row["required"]
                self.assertTrue(model.attempt_breakthrough()[0])
                self.assertIn(key, model.data["attainments"])
                outcomes.add(model.data["attainments"][key]["name"])
        self.assertEqual(9, len(outcomes))

    def test_death_rebirth_records_chronicle_and_preserves_dao(self):
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 4
        self.model.data["pathId"] = "jade_current"
        self.model.data["attainments"]["foundation"] = {"quality": 2, "name": "Нефритовое основание"}
        self.model.data["ageElapsedSeconds"] = self.model.lifespan_years() - STARTING_AGE
        self.model.data["dead"] = True
        gain = self.model.reincarnation_gain()
        self.assertGreater(gain, 0)
        self.assertTrue(self.model.reincarnate()[0])
        self.assertEqual(gain, self.model.data["daoPoints"])
        self.assertEqual(1, self.model.data["rebirths"])
        self.assertEqual("Нефритовый поток", self.model.data["chronicle"][0]["path"])
        self.assertIn("jade_current", self.model.data["discoveredPaths"])

    def test_voluntary_rebirth_is_penalized_against_natural_death(self):
        self.model.data["realmIndex"] = 2
        self.model.data["sublevel"] = 3
        voluntary = self.model.dao_breakdown(voluntary=True)["total"]
        natural = self.model.dao_breakdown(voluntary=False)["total"]
        self.assertGreater(natural, voluntary)
        self.model.data["realmIndex"] = 4
        self.model.data["sublevel"] = 9
        self.assertEqual(
            self.model.dao_breakdown(voluntary=False)["total"],
            self.model.dao_breakdown(voluntary=True)["total"],
        )

    def test_meta_upgrades_have_caps_increasing_costs_and_diminishing_bonus(self):
        self.model.data["daoPoints"] = 1000
        previous_cost = 0
        for _ in range(8):
            projection = next(row for row in self.model.presentation()["metaUpgrades"] if row["id"] == "meridian_memory")
            self.assertGreater(projection["cost"], previous_cost)
            previous_cost = projection["cost"]
            self.assertTrue(self.model.buy_meta_upgrade("meridian_memory")[0])
        self.assertFalse(self.model.buy_meta_upgrade("meridian_memory")[0])
        self.assertLess(self.model._rank_bonus(8, .12), 8 * .12)

    # ----------------------------------------------------------- сохранения

    def test_schema_one_save_is_migrated_without_losing_progress(self):
        old = {
            "schemaVersion": 1, "lastUpdatedUtc": self.clock.value,
            "activeActivityId": "copy_scriptures", "activeProgressSeconds": 3.0,
            "realmIndex": 1, "sublevel": 4,
            "resources": {"copper": 25.0, "herbs": 2.0, "spirit_stones": 0.0},
            "attributes": {"body": 50.0, "qi": 100.0, "insight": 20.0, "spirit": 1.0},
            "activities": {row.definition_id: {"level": 0, "xp": 0.0, "cycles": 0} for row in ACTIVITIES[:10]},
            "daoPoints": 3, "totalDaoEarned": 5, "rebirths": 2,
            "metaUpgrades": {"meridian_memory": 1, "artisan_memory": 0, "patient_soul": 0},
            "lifetimeSeconds": 999, "allTimeSeconds": 1000,
        }
        self.path.write_text(json.dumps(old), encoding="utf-8")
        loaded = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        self.assertEqual(1, loaded.migrated_from_schema)
        self.assertEqual(ASCENSION_SCHEMA, loaded.data["schemaVersion"])
        self.assertEqual(25, loaded.data["resources"]["copper"])
        self.assertEqual(3, loaded.data["daoPoints"])
        self.assertIn("soul_awakening", loaded.data["activities"])

    def test_schema_two_save_keeps_peak_path_and_dao(self):
        payload = {
            "schemaVersion": 2, "lastUpdatedUtc": self.clock.value,
            "activeActivityId": "mirror_meditation", "activeProgressSeconds": 5.0,
            "realmIndex": 3, "sublevel": 6, "pathId": "silent_mirror", "pendingPathId": "",
            "resources": {"copper": 40.0, "herbs": 4.0, "spirit_stones": 12.0},
            "attributes": {"body": 90.0, "qi": 800.0, "insight": 400.0, "spirit": 120.0},
            "activities": {row.definition_id: {"level": 3, "xp": 1.0, "cycles": 12} for row in ACTIVITIES},
            "ageElapsedSeconds": 120.0, "dead": False, "deathCause": "", "warningsSeen": [],
            "attainments": {"foundation": {"quality": 3, "name": "Безупречное основание Пустого сердца"}},
            "daoPoints": 21, "totalDaoEarned": 55, "rebirths": 4,
            "metaUpgrades": {row["id"]: 1 for row in __import__("core.ascension.legacy", fromlist=["META_UPGRADES"]).META_UPGRADES},
            "chronicle": [{"life": 1, "realm": "Золотое ядро · 1", "path": "Безмолвное зеркало", "age": 90.0, "dao": 11, "cause": "Срок исчерпан"}],
            "knownMilestones": ["realm:1"], "discoveredPaths": ["silent_mirror"],
            "lifetimeSeconds": 500.0, "allTimeSeconds": 9000.0,
        }
        self.path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        loaded = AscensionIncrementalState(self.path, clock=self.clock, seconds_per_year=1)
        self.assertEqual(2, loaded.migrated_from_schema)
        self.assertEqual(ASCENSION_SCHEMA, loaded.data["schemaVersion"])
        self.assertEqual("silent_mirror", loaded.data["pathId"])
        self.assertEqual(3, loaded.data["realmIndex"])
        self.assertEqual(21, loaded.data["daoPoints"])
        self.assertEqual(4, loaded.data["rebirths"])
        self.assertEqual(1, len(loaded.data["chronicle"]))
        self.assertEqual("broken_treatise", loaded.data["techniqueId"])
        self.assertEqual({}, loaded.data["discoveries"])
        self.assertEqual(0.0, loaded.data["resources"]["beast_blood"])

    def test_atomic_save_and_projection(self):
        self.model.select_activity("copy_scriptures")
        self.model.save()
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(ASCENSION_SCHEMA, payload["schemaVersion"])
        state = self.model.presentation()
        self.assertEqual("Закалка тела", state["realmName"])
        self.assertIn("lifeProgress", state)
        self.assertIn("visual", state)
        self.assertIn("codex", state)

    @unittest.skipUnless(HAS_QT, "PySide6 is not installed in this environment")
    def test_bridge_projection(self):
        bridge = AscensionBridge(model=self.model)
        try:
            self.assertEqual("Закалка тела", bridge.state["realmName"])
            # The bridge contract is to forward the model projection.  A fixed
            # content count made this Qt-only check fail whenever visibility
            # rules changed while both bridge and model were correct.
            self.assertEqual(self.model.presentation()["activities"], bridge.activities)
            self.assertGreater(len(bridge.activities), 0)
            self.assertFalse(bridge.paused)
            bridge.togglePause()
            self.assertTrue(bridge.paused)
        finally:
            bridge._timer.stop()

    # ------------------------------------------------------------------- QML

    def test_qml_uses_stable_list_models_and_the_new_visual_layer(self):
        qml = (Path(__file__).parents[1] / "ui" / "qml" / "AscensionWindow.qml").read_text(encoding="utf-8")
        self.assertIn("ListModel { id: livelihoodModel }", qml)
        self.assertIn("target.setProperty", qml)
        self.assertNotIn('model: window.rows("livelihood")', qml)
        self.assertIn("PortraitStack", qml)
        self.assertIn("PathAura", qml)
        self.assertIn("CoreSigil", qml)
        self.assertIn("ВРЕМЯ ОСТАНОВЛЕНО", qml)
        self.assertIn("NoticeStack", qml)
        self.assertIn("BarSection", qml)
        self.assertIn("selectNextOrigin", qml)
        self.assertIn("СЛЕДУЮЩЕЕ РОЖДЕНИЕ", qml)
        self.assertIn("РЕМЕСЛО ЭТОЙ ЖИЗНИ", qml)
        self.assertIn("ГЛАВНАЯ ТЕХНИКА", qml)
        self.assertIn("ПОДГОТОВКА БОЛЬШОГО ПРОРЫВА", qml)
        self.assertIn("ЧТО ДУША УНЕСЁТ С СОБОЙ", qml)
        self.assertIn("restoreTechnique", qml)
        self.assertIn("toggleAid", qml)
        self.assertIn("toggleMemory", qml)
        self.assertIn("resetGame", qml)
        # Notices used to sit across the top and cover the bar just clicked.
        self.assertNotIn("id: toast", qml)

    def test_every_qml_file_passes_the_static_check(self):
        """Catches the class of QML bug that renders as an empty panel, not a crash."""
        root = Path(__file__).parents[1] / "ui" / "qml"
        available = {row.stem for row in root.rglob("*.qml")}
        problems = []
        for path in sorted(root.rglob("*.qml")):
            problems.extend(check_file(path, available))
        self.assertEqual([], problems)

    def test_greedy_balance_probe_has_no_dead_path_or_runaway_first_life(self):
        for path_id in PATHS:
            lives = simulate(path_id, lives=9)
            self.assertIn("Собирание Ци", lives[0]["realm"])
            self.assertNotIn("Зарождающаяся Душа", lives[0]["realm"])
            self.assertIn("Зарождающаяся Душа", lives[-1]["realm"])


if __name__ == "__main__":
    unittest.main()
