"""Acceptance trace for SB4 using only public commands from a real start."""

from __future__ import annotations

from core.mecultivate.prototype_state import PrototypeState


def require(ok, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def main() -> int:
    state = PrototypeState(seed="mecultivate-static-highland", province_mode=True)
    state.dismiss_notice()
    state.set_paused(False)
    start_place = state.current_place_view()["name"]

    require(state.start_activity("road_training"), "дорожная выучка не началась")
    state.advance(42.0)
    if state.activity is not None:
        state.stop_activity()
    require("source_road_dodge" in state.build.technique_progress.observed_sources,
            "дорожная выучка не открыла первый приём")
    require(state.study_technique_source("source_road_dodge").ok,
            "уворот не изучен")
    require(state.practice_technique("dodge").ok,
            "уворот не отработан")

    require(state.begin_encounter("training_duel").ok,
            "первый учебный бой не открыт")
    first_seed = state.encounters.active().seed
    require(state.start_combat("cautious", "hold_ground", ("dodge",)),
            "первая связка не подтверждена")
    first_result = state.combat_result
    first_reasons = list(state.combat_record["resultReasons"])
    state.complete_combat_replay()
    state.close_combat()

    require(state.study_technique_source("source_block").ok,
            "найденный блок нельзя изучить")
    require(state.begin_encounter("training_duel").ok,
            "повторный бой не открылся после указанного отката")
    second_seed = state.encounters.active().seed
    require(first_seed != second_seed, "повтор использовал seed первого боя")
    require(state.start_combat("balanced", "defeat", ("block", "dodge")),
            "изменённая связка не подтверждена")
    block_xp = state.build.technique_progress.view("block")["experience"]
    require(block_xp > 0, "реально использованный блок не получил опыт")

    print("MeCultivate SB4 · реальная трасса")
    print(f"старт: {start_place}")
    print(f"день после обучения: {int(state.day)}")
    print(f"уворот: {state.build.technique_progress.view('dodge')['levelName']}")
    print(f"первый бой: {first_result}; причин показано: {len(first_reasons)}")
    print(f"второй бой: {state.combat_result}; опыт блока: {block_xp}")
    print(f"экземпляров: {len(state.encounters.instances)}; боёв: {state.encounters.combat_count}")
    print("seed повторов различаются: да")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
