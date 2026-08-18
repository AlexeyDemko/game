"""Qt Quick presentation bridge for Heavenly Flow.

QML receives presentation snapshots only. Every gameplay mutation goes back
through GameEngine, keeping the Python simulation independent from Qt.
"""

from __future__ import annotations

import math
import time
from typing import Optional

from PySide6.QtCore import QObject, Property, QTimer, Signal, Slot

from core.config import CHRONICLE_VISIBLE_EVENTS, NPC_CHRONICLE_VISIBLE_EVENTS
from core.time_system import TimeSpeed
from systems.items import ItemType
from systems.cultivation_localization import ELEMENT_RU, localize_method_projection, localize_session_preview
from core.localization import translate


class GameBridge(QObject):
    stateChanged = Signal()
    saveStateChanged = Signal()
    toastRequested = Signal(str, bool)
    battleAccepted = Signal(int)

    INVENTORY_CATEGORIES = ["All", "Equipment", "Techniques", "Pills", "Artifacts", "Materials", "Other"]
    FATE_CATEGORIES = ["Tracked", "Living", "Exceptional", "Dead", "Archived", "All"]

    def __init__(self, engine, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.engine = engine
        self._selected_region_id: Optional[int] = None
        self._selected_place_id: Optional[int] = None
        self._selected_npc_id: Optional[int] = None
        self._selected_item_name: Optional[str] = None
        self._inventory_category = "All"
        self._fate_category = "Living"
        self._selected_battle_id: Optional[int] = None
        self._cultivation_session_hours = 4
        self._cultivation_session_focus = "method_state"
        self._cultivation_session_action = ""
        self._breakthrough_approach = "balanced"
        self._rebirth_snapshot_emitted = False
        self._language = getattr(engine, "saved_locale", "ru")
        # Map coordinates are presentation state rather than simulation state.
        # Keeping them here lets a tracked NPC finish a visible journey even
        # when the accelerated simulation has already made several decisions.
        self._entity_motion: dict[int, dict] = {}
        if self.engine.player:
            self._selected_region_id = self.engine.player.region_id
            self._selected_place_id = self.engine.player.current_place_id

        self._refresh_timer = QTimer(self)
        self._refresh_timer.timeout.connect(self.refresh)
        self._refresh_timer.start(160)

    @Slot()
    def refresh(self) -> None:
        # During the life-end chooser the simulation is paused and its option
        # models are stable. Emitting a brand-new QVariantList every 160 ms can
        # reset ComboBox selection in QML, so publish the pending snapshot once
        # and wait for an explicit rebirth action.
        pending = bool(self.engine.get_rebirth_state().get("pending", False))
        if pending and self._rebirth_snapshot_emitted:
            return
        self._rebirth_snapshot_emitted = pending
        self.stateChanged.emit()

    def _notify(self, message: str, success: bool = True) -> None:
        self.toastRequested.emit(message, success)
        self.stateChanged.emit()

    @Property(str, notify=stateChanged)
    def language(self) -> str:
        return self._language

    @Slot(str)
    def setLanguage(self, language: str) -> None:
        if language in {"ru", "en"} and language != self._language:
            self._language = language
            self.engine.saved_locale = language
            self.stateChanged.emit()

    @Property("QVariantMap", notify=saveStateChanged)
    def saveState(self) -> dict:
        return dict(self.engine.last_save_status)

    @Property("QVariantList", notify=saveStateChanged)
    def saveSlots(self) -> list[dict]:
        if not self.engine.database:
            return []
        return self.engine.save_repository.list_slots()

    @Slot(str, result=bool)
    def saveGame(self, slot_id: str = "manual_1") -> bool:
        ok, message = self.engine.save_game(slot_id or "manual_1", locale=self._language)
        self.saveStateChanged.emit()
        self._notify(message, ok)
        return ok

    @Slot(str, result=bool)
    def loadGame(self, slot_id: str) -> bool:
        ok, message = self.engine.load_game(slot_id)
        self.saveStateChanged.emit()
        self._notify(message, ok)
        return ok

    @Slot(str, str, result=str)
    def t(self, key: str, fallback: str = "") -> str:
        return translate(self._language, key, fallback)

    @Property("QVariantMap", notify=stateChanged)
    def featureFlags(self) -> dict:
        return dict(self.engine.player.feature_unlocks) if self.engine.player else {}

    # ------------------------------------------------------------------
    # Global/world snapshots
    # ------------------------------------------------------------------
    @Property("QVariantMap", notify=stateChanged)
    def gameTime(self) -> dict:
        info = self.engine.game_time
        return {
            "day": int(info.get("day", 0)),
            "hour": int(info.get("hour", 0)),
            "tick": int(self.engine.current_tick),
            "speed": self.engine.time_system.speed.value,
            "paused": bool(self.engine.time_system.is_paused),
            "pauseLocked": bool(self.engine._pause_tokens),
            "pauseReason": (
                "Prologue decision" if self.engine.get_pending_prologue(self._language)
                else "Pending combat decision" if self.engine.get_pending_combat()
                else "Cultivation risk warning" if self.engine.get_pending_cultivation_session()
                else "Story decision" if self.engine.get_pending_story(self._language)
                else ""
            ),
        }

    @Property("QVariantMap", notify=stateChanged)
    def worldInfo(self) -> dict:
        world = self.engine.world
        if not world:
            return {}
        return {
            "name": world.name,
            "era": world.era,
            "seed": world.seed,
            "qiDensity": world.qi_density,
            "aggressiveness": world.aggressiveness,
            "regions": len(world.regions),
            "sects": len(world.sects),
            "livingNpcs": sum(1 for npc in world.npcs if npc.is_alive),
            "knownNpcs": len(self.engine.get_known_npcs()),
        }

    def _region_positions(self) -> dict[int, tuple[float, float]]:
        world = self.engine.world
        if not world or not world.regions:
            return {}
        # Geography owns stable coordinates; UI, travel time and markers all
        # consume the same source of truth.
        return {region.id: (region.map_x, region.map_y) for region in world.regions}

    @staticmethod
    def _npc_map_target(npc_id: int, region_id: int, positions: dict[int, tuple[float, float]]) -> tuple[float, float]:
        """Return a stable personal offset inside a region.

        The previous implementation included the current simulation tick in the
        angle, so every UI refresh supplied a new destination. At high speed the
        destination could also reverse before QML finished its animation.
        """
        rx, ry = positions[region_id]
        phase = npc_id * 1.77
        radius = 0.028 + (npc_id % 4) * 0.006
        return (
            max(0.04, min(0.96, rx + math.cos(phase) * radius)),
            max(0.06, min(0.94, ry + math.sin(phase * 1.13) * radius)),
        )

    def _npc_presentation_position(
        self,
        npc,
        positions: dict[int, tuple[float, float]],
        now: float,
    ) -> tuple[float, float, int]:
        """Advance an NPC marker towards its stable region target in real time."""
        state = self._entity_motion.get(npc.id)
        if state is None:
            x, y = self._npc_map_target(npc.id, npc.region_id, positions)
            state = {
                "x": x, "y": y, "target_x": x, "target_y": y,
                "region_id": npc.region_id, "pending_region_id": None,
                "pending_tick": self.engine.current_tick, "updated_at": now,
            }
            self._entity_motion[npc.id] = state

        # Do not retarget a marker while it is still crossing the map. This is
        # what removes the rapid A→B→A reversal seen at ×4/×8 simulation speed.
        distance_to_target = math.hypot(state["target_x"] - state["x"], state["target_y"] - state["y"])
        if npc.region_id != state["region_id"] and distance_to_target <= 0.012:
            if state["pending_region_id"] != npc.region_id:
                state["pending_region_id"] = npc.region_id
                state["pending_tick"] = self.engine.current_tick
            elif self.engine.current_tick - state["pending_tick"] >= 3:
                target_x, target_y = self._npc_map_target(npc.id, npc.region_id, positions)
                state.update({
                    "target_x": target_x, "target_y": target_y,
                    "region_id": npc.region_id, "pending_region_id": None,
                })
        elif npc.region_id == state["region_id"]:
            state["pending_region_id"] = None

        elapsed = max(0.0, min(0.35, now - state["updated_at"]))
        dx = state["target_x"] - state["x"]
        dy = state["target_y"] - state["y"]
        distance = math.hypot(dx, dy)
        if distance > 0.0001 and elapsed > 0.0:
            # About five seconds for a long journey across the first map.
            step = min(distance, 0.13 * elapsed)
            state["x"] += dx / distance * step
            state["y"] += dy / distance * step
        state["updated_at"] = now
        return state["x"], state["y"], state["region_id"]

    @Property("QVariantList", notify=stateChanged)
    def regions(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        positions = self._region_positions()
        known_ids = {npc.id for npc in self.engine.get_known_npcs()}
        return [{
            "id": region.id,
            "name": region.name,
            "type": region.type,
            "element": region.element,
            "qi": region.qi_density,
            "danger": region.danger_level,
            "resources": list(region.resources),
            "hidden": region.hidden_locations,
            "connections": list(region.connections),
            "npcCount": sum(1 for npc in world.npcs if npc.is_alive and npc.region_id == region.id),
            "knownCount": sum(1 for npc in world.npcs if npc.is_alive and npc.region_id == region.id and npc.id in known_ids),
            "playerHere": bool(self.engine.player and self.engine.player.region_id == region.id),
            "controllerId": region.controller_id or 0,
            "controller": self.engine.world.get_sect_name(region.controller_id) if region.controller_id else "Unclaimed",
            "selected": region.id == self._selected_region_id,
            "x": positions.get(region.id, (0.5, 0.5))[0],
            "y": positions.get(region.id, (0.5, 0.5))[1],
        } for region in world.regions]

    @Property("QVariantList", notify=stateChanged)
    def regionConnections(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        positions = self._region_positions()
        seen = set()
        result = []
        for region in world.regions:
            for other_id in region.connections:
                key = tuple(sorted((region.id, int(other_id))))
                if key in seen or int(other_id) not in positions:
                    continue
                seen.add(key)
                x1, y1 = positions[region.id]
                x2, y2 = positions[int(other_id)]
                result.append({"from": region.id, "to": int(other_id), "x1": x1, "y1": y1, "x2": x2, "y2": y2})
        return result

    @Property("QVariantList", notify=stateChanged)
    def places(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        current_id = getattr(self.engine.player, "current_place_id", None)
        travelling = self.engine.travel_status()
        active_targets = {quest.get("target_place_id") for quest in self.engine.player.active_quests if quest.get("state") == "active"}
        return_targets = {quest.get("giver_place_id") for quest in self.engine.player.active_quests if quest.get("state") == "return"}
        return [{
            "id": place.id, "name": place.name_ru if self._language == "ru" else place.name, "kind": place.kind,
            "regionId": place.region_id, "x": place.map_x, "y": place.map_y,
            "danger": place.danger, "services": list(place.services),
            "definitionId": place.definition_id,
            "description": place.description_ru if self._language == "ru" else place.description,
            "provinceState": place.province_state,
            "selected": place.id == self._selected_place_id,
            "playerHere": place.id == current_id and not travelling.get("active"),
            "locked": not self.engine.can_enter_place(place),
            "accessRealm": place.access_realm,
            "questTarget": place.id in active_targets or place.id in return_targets,
        } for place in world.places if place.discovered]

    @Property("QVariantList", notify=stateChanged)
    def placeConnections(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        result = []
        for route in getattr(world, "routes", []):
            if not route.discovered:
                continue
            origin, target = world.get_place(route.from_place_id), world.get_place(route.to_place_id)
            if not origin or not target:
                continue
            points = [[origin.map_x, origin.map_y], *[list(row) for row in route.waypoints], [target.map_x, target.map_y]]
            result.append({
                "id": route.route_id, "name": route.name_ru if self._language == "ru" else route.name,
                "x1": origin.map_x, "y1": origin.map_y, "x2": target.map_x, "y2": target.map_y,
                "points": points, "major": route.danger_tier <= 2, "dangerTier": route.danger_tier,
                "hours": route.base_hours, "terrain": route.terrain, "state": route.state, "open": route.open,
            })
        return result

    @Property("QVariantList", notify=stateChanged)
    def mapFog(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        return [{"x": place.map_x, "y": place.map_y, "radius": 0.16 if place.kind == "landmark" else 0.13}
                for place in world.places if not place.discovered]

    @Property("QVariantList", notify=stateChanged)
    def worldEntities(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        positions = self._region_positions()
        known_ids = {npc.id for npc in self.engine.get_known_npcs()}
        tracked_ids = set(self.engine.player.tracked_npcs) if self.engine.player else set()
        now = time.monotonic()
        entities = []
        # The map is an overview, not a crowd simulator. Always show tracked and
        # known fated people, plus one known representative per region.
        representatives = {}
        for npc in world.npcs:
            if npc.is_alive and npc.id in known_ids:
                current = representatives.get(npc.region_id)
                strength = (npc.cultivation.stage, npc.cultivation.sublevel, npc.talent)
                if current is None or strength > current[0]:
                    representatives[npc.region_id] = (strength, npc.id)
        visible_ids = set(tracked_ids)
        visible_ids.update(row[1] for row in representatives.values())
        visible_ids.update(npc.id for npc in world.npcs if npc.is_alive and npc.is_fated and npc.id in known_ids)
        live_ids = {npc.id for npc in world.npcs if npc.is_alive}
        for stale_id in set(self._entity_motion) - live_ids:
            self._entity_motion.pop(stale_id, None)
        for npc in world.npcs:
            if not npc.is_alive or npc.region_id not in positions or npc.id not in visible_ids:
                continue
            physical_position = self.engine.npc_intent_system.map_position(npc, world, self.engine.current_tick)
            if physical_position is not None:
                x, y, presented_region_id = physical_position
                if not getattr(npc, "travel_state", {}).get("active"):
                    # Several people can share a real place without becoming one
                    # unreadable marker. The offset is stable and cosmetic only.
                    x += math.cos(npc.id * 1.77) * 0.008
                    y += math.sin(npc.id * 1.31) * 0.008
            else:
                x, y, presented_region_id = self._npc_presentation_position(npc, positions, now)
            travel = getattr(npc, "travel_state", {})
            entities.append({
                "id": npc.id,
                "name": npc.name if npc.id in known_ids else "Unknown cultivator",
                "known": npc.id in known_ids,
                "tracked": npc.id in tracked_ids,
                "fated": bool(npc.is_fated and npc.id in known_ids),
                "fateColor": getattr(npc, "fate_color", "#70809b"),
                "path": npc.cultivation.path,
                "realm": npc.cultivation.get_stage_name(),
                "travelling": bool(travel.get("active")),
                "intent": travel.get("intentRu" if self._language == "ru" else "intent", ""),
                "eta": max(0, int(travel.get("arrivalTick", self.engine.current_tick)) - self.engine.current_tick) if travel.get("active") else 0,
                "regionId": presented_region_id,
                "x": x,
                "y": y,
            })
        if self.engine.player and self.engine.player.region_id in positions:
            travel = self.engine.travel_status()
            current_place = self.engine.current_place
            if travel.get("active"):
                progress = travel.get("progress", 0.0) / 100.0
                x = travel["fromX"] + (travel["toX"] - travel["fromX"]) * progress
                y = travel["fromY"] + (travel["toY"] - travel["fromY"]) * progress
            elif current_place:
                x, y = current_place.map_x, current_place.map_y
            else:
                x, y = positions[self.engine.player.region_id]
            entities.append({
                "id": -1, "name": self.engine.player.name, "known": True, "tracked": True,
                "fated": True, "player": True, "fateColor": "#f3c866",
                "path": self.engine.player.cultivation.path,
                "realm": self.engine.player.cultivation.get_stage_name(),
                "activity": getattr(self.engine.player, "activity", "cultivate"),
                "regionId": self.engine.player.region_id,
                "x": x, "y": y - 0.018,
            })
        return entities

    @Property("QVariantList", notify=stateChanged)
    def worldIncidents(self) -> list[dict]:
        positions = self._region_positions()
        icons = {"combat": "⚔", "death": "☠", "player_death": "☠", "sect_war": "🔥", "territory_shift": "⚑", "fated_birth": "✦", "destiny_escape": "◈", "travel": "➜"}
        result = []
        for row in self.engine.get_world_incidents():
            region_id = int(row.get("region_id", 0) or 0)
            if region_id not in positions:
                continue
            x, y = positions[region_id]
            jitter = ((row.get("id", 0) % 5) - 2) * 0.018
            result.append({
                "id": row.get("id", 0), "type": row.get("type", "event"),
                "title": row.get("title", "World incident"), "regionId": region_id,
                "icon": icons.get(row.get("type"), "✧"),
                "x": max(0.05, min(0.95, x + jitter)),
                "y": max(0.06, min(0.94, y - 0.075)),
            })
        return result

    @Property("QVariantMap", notify=stateChanged)
    def selectedRegion(self) -> dict:
        world = self.engine.world
        if not world or self._selected_region_id is None:
            return {}
        region = next((row for row in world.regions if row.id == self._selected_region_id), None)
        if not region:
            return {}
        return {
            "id": region.id, "name": region.name, "type": region.type, "element": region.element,
            "qi": region.qi_density, "danger": region.danger_level,
            "resources": ", ".join(region.resources) or "Unknown", "hidden": region.hidden_locations,
            "connections": ", ".join(self.engine.get_region_name(rid) for rid in region.connections) or "None",
            "npcCount": sum(1 for npc in world.npcs if npc.is_alive and npc.region_id == region.id),
            "knownCount": sum(1 for npc in self.engine.get_known_npcs() if npc.is_alive and npc.region_id == region.id),
            "playerHere": bool(self.engine.player and self.engine.player.region_id == region.id),
            "controller": world.get_sect_name(region.controller_id) if region.controller_id else "Unclaimed",
            "canTravel": bool(self.engine.player and region.id != self.engine.player.region_id and region.id in next((row.connections for row in world.regions if row.id == self.engine.player.region_id), [])),
        }

    @Property("QVariantMap", notify=stateChanged)
    def selectedPlace(self) -> dict:
        place = self.engine.get_place(self._selected_place_id)
        if not place:
            return {}
        region = next((row for row in self.engine.world.regions if row.id == place.region_id), None)
        current = self.engine.current_place
        quest = self.engine.get_available_quest(place.id)
        quest_view = dict(quest) if quest else {}
        if quest_view and self._language == "ru":
            quest_view["name"] = quest_view.get("name_ru", quest_view.get("name", ""))
            quest_view["description"] = quest_view.get("description_ru", quest_view.get("description", ""))
        source_routes = self.engine.get_resource_source_routes(place.id)
        if self._language == "ru":
            route_ru = {
                "work_share": "Работа за долю", "direct_gather": "Самостоятельный сбор",
                "garden_work": "Работа в саду", "night_harvest": "Ночной сбор",
                "array_service": "Обслуживание формации", "ruin_salvage": "Разбор руин",
                "quarry_shift": "Смена в шахте", "tailings_gather": "Перебор отвалов",
            }
            for row in source_routes:
                row["resourceName"] = row.get("resourceNameRu", row.get("resourceName", ""))
                row["name"] = route_ru.get(row.get("id"), row.get("name", ""))
        return {
            "id": place.id, "name": place.name_ru if self._language == "ru" else place.name,
            "kind": ({"city": "Город", "settlement": "Поселение", "sect": "Секта", "danger": "Опасная зона", "landmark": "Достопримечательность"}.get(place.kind, place.kind.title()) if self._language == "ru" else place.kind.title()),
            "kindKey": place.kind, "region": region.name if region else "Unknown",
            "description": place.description_ru if self._language == "ru" else place.description, "danger": place.danger,
            "provinceState": place.province_state,
            "services": " • ".join(place.services) or "No services",
            "playerHere": bool(current and current.id == place.id and not self.engine.travel_status().get("active")),
            "canTravel": bool(not self.engine.travel_status().get("active") and (not current or current.id != place.id) and self.engine.can_enter_place(place)),
            "locked": not self.engine.can_enter_place(place),
            "lockReason": f"Requires realm {place.access_realm} or sect recognition" if not self.engine.can_enter_place(place) else "",
            "hasShop": "Shop" in place.services or "Pill Pavilion" in place.services,
            "hasQuestBoard": "Quest Board" in place.services or bool(quest_view),
            "quest": quest_view,
            "resourceSources": source_routes,
            "knownThreats": [{
                "id": row.get("population_id", ""),
                "name": row.get("name", "Unknown population"),
                "tier": f"Realm {row.get('stage', 1)} · level {row.get('sublevel', 1)}",
                "budget": row.get("budget", 0),
                "count": row.get("count", 0),
            } for row in place.enemy_populations],
        }

    @Property("QVariantList", notify=stateChanged)
    def shopStock(self) -> list[dict]:
        rows = self.engine.get_shop_stock(self._selected_place_id) if self._selected_place_id else []
        if self._language == "ru":
            for row in rows:
                row["name"] = row.get("nameRu", row.get("name", ""))
        return rows

    @Property("QVariantList", notify=stateChanged)
    def activeQuests(self) -> list[dict]:
        rows = [dict(row) for row in self.engine.player.active_quests] if self.engine.player else []
        if self._language == "ru":
            for row in rows:
                row["name"] = row.get("name_ru", row.get("name", ""))
                row["description"] = row.get("description_ru", row.get("description", ""))
                localized_approaches = []
                for approach in row.get("approaches", []):
                    view = dict(approach)
                    view["name"] = view.get("name_ru", view.get("name", ""))
                    view["description"] = view.get("description_ru", view.get("description", ""))
                    localized_approaches.append(view)
                row["approaches"] = localized_approaches
        return rows

    # ------------------------------------------------------------------
    # Player/build
    # ------------------------------------------------------------------
    @Property("QVariantMap", notify=stateChanged)
    def player(self) -> dict:
        player = self.engine.player
        if not player:
            return {}
        pill_bonus = player.inventory.get_breakthrough_bonus(player.cultivation.stage)
        chance = self.engine.cultivation_system.get_breakthrough_chance(player, pill_bonus) if player.cultivation.can_breakthrough() else 0.0
        travel = self.engine.travel_status()
        current_place = self.engine.current_place
        stones = player.inventory.get_item("Basic Spirit Stone")
        return {
            "name": player.name, "age": round(player.exact_age, 1),
            "lifespan": round(player.lifespan_years, 1), "yearsRemaining": round(player.years_remaining, 1),
            "alive": player.is_alive, "activity": getattr(player, "activity", "cultivate"),
            "realm": player.cultivation.get_stage_name(), "level": player.cultivation.sublevel,
            "next": player.cultivation.get_next_stage_name(), "progress": round(player.cultivation.progress, 3),
            "path": player.cultivation.path, "flow": round(player.cultivation_flow, 3),
            "flowState": player.cultivation_flow_state, "gain": round(player.last_cultivation_gain, 4),
            "talent": player.talent, "luck": player.luck,
            "hp": round(player.hp, 1), "maxHp": round(player.max_hp, 1),
            "qi": round(player.qi, 1), "maxQi": round(player.max_qi, 1),
            "region": self.engine.get_region_name(player.region_id),
            "place": current_place.name if current_place else "On the road",
            "spiritStones": stones.quantity if stones else 0,
            "travelling": travel.get("active", False), "travelProgress": travel.get("progress", 0.0),
            "travelTarget": travel.get("target", ""), "travelHours": travel.get("hoursRemaining", 0),
            "techniqueCount": len(player.techniques), "activeTechniqueCount": len(player.active_technique_ids),
            "inventorySlots": player.inventory.used_slots, "inventoryMax": player.inventory.max_slots,
            "breakthroughChance": round(chance * 100.0, 1), "canBreakthrough": player.cultivation.can_breakthrough(),
            "eyeReady": self.engine.is_heavenly_eye_available(), "eyeStatus": self.engine.heavenly_eye_status(),
            "pity": self.engine.gacha_system.pity_counter, "daoPoints": player.dao_points, "rebirths": player.rebirth_count,
            "wounds": [dict(row) for row in player.wounds],
            "woundSummary": " · ".join(row.get("name", "Wound") for row in player.wounds) or "None",
        }

    @Property("QVariantMap", notify=stateChanged)
    def cultivationMethod(self) -> dict:
        method = self.engine.player.cultivation_method if self.engine.player else None
        if not method:
            return {}
        resource = self.engine.player.inventory.get_item(method.resource_name)
        state_rows = []
        if method.definition_id == "method.five_elements.fragmented":
            state_rows = [
                {
                    "name": ELEMENT_RU.get(element, element) if self._language == "ru" else element,
                    "value": f"{float(value):.1f}",
                    "detail": "хранилище элемента" if self._language == "ru" else "element reservoir",
                }
                for element, value in method.state.get("reservoirs", {}).items()
            ] + [
                {"name": "Перекос" if self._language == "ru" else "Imbalance", "value": f"{float(method.state.get('imbalance', 0)):.1f}", "detail": "разница между хранилищами" if self._language == "ru" else "difference between reservoirs"},
                {"name": "Звенья круга" if self._language == "ru" else "Cycle links", "value": str(method.state.get("cycle_links", 0)), "detail": "встроенные превращения" if self._language == "ru" else "integrated transformations"},
            ]
        elif method.definition_id == "method.yin_yang.faded_turning":
            state_rows = [
                {"name": "Инь" if self._language == "ru" else "Yin", "value": f"{float(method.state.get('yin', 0)):.1f}", "detail": "запас холодного начала" if self._language == "ru" else "stored cold pole"},
                {"name": "Ян" if self._language == "ru" else "Yang", "value": f"{float(method.state.get('yang', 0)):.1f}", "detail": "запас светлого начала" if self._language == "ru" else "stored bright pole"},
                {"name": "Начало" if self._language == "ru" else "Polarity", "value": ({"yin": "Инь", "yang": "Ян"}.get(str(method.state.get("polarity", "yin")), str(method.state.get("polarity", "yin")).title()) if self._language == "ru" else str(method.state.get("polarity", "yin")).title()), "detail": "действующее начало" if self._language == "ru" else "current active pole"},
                {"name": "Смута" if self._language == "ru" else "Turbulence", "value": f"{float(method.state.get('turbulence', 0)):.1f}", "detail": "опасная нагрузка перехода" if self._language == "ru" else "unsafe transition load"},
                {"name": "Обращения" if self._language == "ru" else "Transitions", "value": str(method.state.get("transition_count", 0)), "detail": "завершённые переходы" if self._language == "ru" else "completed turns"},
            ]
        else:
            body_names = {"skin": "Кожа", "sinew": "Сухожилия", "bone": "Кости", "organs": "Органы", "marrow": "Костный мозг"}
            state_rows = [
                {
                    "name": body_names.get(part, part.title()) if self._language == "ru" else part.title(),
                    "value": f"{float(values.get('temper', 0)):.1f}",
                    "detail": ((f"нагрузка {float(values.get('stress', 0)):.1f} · повреждение {float(values.get('damage', 0)):.1f}") if self._language == "ru" else f"stress {float(values.get('stress', 0)):.1f} · damage {float(values.get('damage', 0)):.1f}"),
                }
                for part, values in method.state.get("parts", {}).items()
            ] + [
                {"name": "Жар" if self._language == "ru" else "Heat", "value": f"{float(method.state.get('heat', 0)):.1f}", "detail": "текущий жар закалки" if self._language == "ru" else "current tempering heat"},
                {"name": "Долг восстановления" if self._language == "ru" else "Recovery debt", "value": f"{float(method.state.get('recovery_debt', 0)):.1f}", "detail": "нагрузка, которую ещё предстоит погасить" if self._language == "ru" else "load awaiting recovery"},
            ]
        nodes = method.node_projection()
        visible_nodes = []
        locked_teaser_added = False
        for node in nodes:
            if node.get("status") in {"chosen", "available"}:
                visible_nodes.append(node)
            elif not locked_teaser_added:
                teaser = dict(node)
                teaser["options"] = []
                teaser["description"] = ("Более глубокий слой повреждённого писания; его пути пока невозможно прочесть." if self._language == "ru" else "A later layer of the damaged scripture; its alternatives remain unreadable.")
                visible_nodes.append(teaser)
                locked_teaser_added = True
        next_condition = method.next_condition
        if self._language == "ru":
            next_node = method.next_node
            if next_node is None:
                next_condition = "Во всех восьми узлах сделан необратимый выбор."
            elif next_node.future_realm > method.level:
                next_condition = f"Этот узел относится к realm {next_node.future_realm} и пока доступен лишь для изучения."
            else:
                missing = max(0, next_node.proof_required - method.completed_sessions)
                next_condition = (f"Нужно завершить ещё {missing} осмысленных сессий перед следующим узлом." if missing else f"Сделайте необратимый выбор в узле {next_node.index}.")
        projection = {
            "id": method.method_id, "name": method.name, "archetype": method.archetype,
            "grade": method.grade, "principle": method.principle, "flaw": method.flaw,
            "scriptureId": method.scripture_id,
            "scriptureName": method.scripture_name_ru if self._language == "ru" else method.scripture_name,
            "scriptureGrade": method.scripture_grade,
            "scriptureIntegrity": round(method.scripture_integrity * 100.0, 1),
            "realmCeiling": method.realm_ceiling_name_ru if self._language == "ru" else method.realm_ceiling_name,
            "scriptureProvenance": method.scripture_provenance,
            "level": method.level, "insight": round(method.insight_progress, 1),
            "refinements": method.refinements, "maxRefinements": method.max_refinements,
            "multiplier": round(method.cultivation_multiplier, 3),
            "resource": method.resource_name, "resourceOwned": resource.quantity if resource else 0,
            "resourceNeeded": method.resource_per_refinement,
            "nextCondition": next_condition,
            "canRefine": method.can_refine(self.engine.player.inventory),
            "completedSessions": method.completed_sessions,
            "nodes": visible_nodes,
            "actions": method.available_actions(),
            "state": dict(method.state),
            "stateRows": state_rows,
            "flawStates": method.flaw_projection(),
        }
        return localize_method_projection(method.definition_id, projection, self._language)

    @Property("QVariantMap", notify=stateChanged)
    def cultivationAnatomy(self) -> dict:
        player = self.engine.player
        if not player:
            return {}
        cult = player.cultivation
        return {
            "vessel": [
                {"id": key, "name": key.title(), "value": round(float(cult.vessel.get(key, 0.0)), 1)}
                for key in ("skin", "sinew", "bone", "organs", "marrow")
            ],
            "vesselReadiness": round(cult.vessel_readiness, 1),
            "meridianCoherence": round(cult.meridian_coherence, 1),
            "openedMeridians": list(cult.meridians.get("opened", [])),
            "blockedMeridians": list(cult.meridians.get("blocked", [])),
            "foundation": [
                {"id": key, "name": key.title(), "value": round(float(cult.foundation.get(key, 0.0)), 1)}
                for key in ("stability", "purity", "coherence")
            ],
            "foundationGrade": str(cult.foundation.get("grade", "unformed")).title(),
            "fatigue": round(float(cult.fatigue), 1),
            "qiPressure": round(float(cult.qi_pressure), 1),
            "conditions": [dict(row) for row in cult.conditions],
            "deviations": [dict(row) for row in cult.deviations],
        }

    @Property("QVariantMap", notify=stateChanged)
    def cultivationPlanner(self) -> dict:
        method = self.engine.player.cultivation_method if self.engine.player else None
        if not method:
            return {}
        action_projection = {"actions": method.available_actions()}
        actions = localize_method_projection(method.definition_id, action_projection, self._language)["actions"]
        eligible_actions = [row for row in actions if row.get("eligible")]
        known_ids = {row["id"] for row in eligible_actions}
        if self._cultivation_session_action not in known_ids:
            self._cultivation_session_action = eligible_actions[0]["id"] if eligible_actions else ""
        plan = {
            "hours": self._cultivation_session_hours,
            "focus": self._cultivation_session_focus,
            "action_id": self._cultivation_session_action,
        }
        preview = self.engine.preview_cultivation_session(plan)
        preview = localize_session_preview(method.definition_id, preview, self._language)
        history = self.engine.get_cultivation_session_history(1)
        last_session = dict(history[-1]) if history else {}
        if self._language == "ru" and last_session:
            localized_action = localize_method_projection(
                method.definition_id, {"actions": [{"id": last_session.get("actionId"), "name": last_session.get("actionName", ""), "description": "", "placeHint": "", "scheduleHint": ""}]}, "ru",
            )["actions"][0]
            last_session["actionName"] = localized_action["name"]
        return {
            "hours": self._cultivation_session_hours,
            "focus": self._cultivation_session_focus,
            "actionId": self._cultivation_session_action,
            "durations": [
                {"id": value, "name": f"{value} ч." if self._language == "ru" else f"{value} hours"} for value in (2, 4, 8, 12)
            ],
            "focuses": [
                {"id": value, "name": ru_label if self._language == "ru" else label} for value, label, ru_label in (
                    ("progress", "Realm progress", "Прогресс realm"), ("method_state", "Method state", "Состояние писания"),
                    ("insight", "Insight", "Постижение"), ("purification", "Purification", "Очищение"),
                    ("meridian", "Meridians", "Меридианы"), ("healing", "Healing", "Исцеление"),
                )
            ],
            "actions": actions,
            "preview": preview,
            "pending": self.engine.get_pending_cultivation_session(),
            "lastSession": last_session,
        }

    @Property("QVariantMap", notify=stateChanged)
    def breakthroughDossier(self) -> dict:
        preview = self.engine.preview_player_breakthrough(self._breakthrough_approach)
        prepared = dict(self.engine.player.cultivation.breakthrough_plan) if self.engine.player else {}
        return {
            "approach": self._breakthrough_approach,
            "approaches": [
                {"id": "safe", "name": "Safe"},
                {"id": "balanced", "name": "Balanced"},
                {"id": "desperate", "name": "Desperate"},
            ],
            "preview": preview,
            "prepared": prepared,
        }

    @Property("QVariantMap", notify=stateChanged)
    def stanceView(self) -> dict:
        player = self.engine.player
        if not player:
            return {}
        policy = dict(player.combat_policy)
        labels = {row.technique_id: row.name for row in player.techniques}
        return {
            "policy": policy.get("policy", "method_flow"),
            "policies": [
                {"id": "method_flow", "name": "Method Flow"},
                {"id": "balanced", "name": "Balanced"},
                {"id": "guarded", "name": "Guarded"},
                {"id": "aggressive", "name": "Aggressive"},
            ],
            "opener": labels.get(policy.get("opener", ""), "Unassigned"),
            "reaction": labels.get(policy.get("reaction", ""), "Unassigned"),
            "movement": labels.get(policy.get("movement", ""), "Unassigned"),
            "core": [labels.get(row, "Unknown form") for row in policy.get("core", [])],
        }

    @Property("QVariantList", notify=stateChanged)
    def playerStats(self) -> list[dict]:
        player = self.engine.player
        if not player:
            return []
        stats = player.get_derived_stats()
        pill_bonus = player.inventory.get_breakthrough_bonus(player.cultivation.stage)
        breakthrough = self.engine.cultivation_system.get_breakthrough_chance(player, pill_bonus) * 100.0 if player.cultivation.can_breakthrough() else 0.0
        return [
            {"name": "Talent", "value": f"{player.talent}", "detail": "Innate cultivation potential"},
            {"name": "Luck", "value": f"{player.luck}", "detail": "Fate and event quality"},
            {"name": "Body", "value": f"{stats['body']:.1f}", "detail": "Physical foundation"},
            {"name": "Soul", "value": f"{stats['soul']:.1f}", "detail": "Spiritual resilience"},
            {"name": "Perception", "value": f"{stats['perception']:.1f}", "detail": "Insight and comprehension"},
            {"name": "Attack", "value": f"{stats['attack']:.1f}", "detail": f"Base {stats['attack_base']:.1f} + technique {stats['attack_technique']:.1f} + gear {stats['attack_equipment']:.1f}"},
            {"name": "Defense", "value": f"{stats['defense']:.1f}", "detail": f"Base {stats['defense_base']:.1f} + technique {stats['defense_technique']:.1f} + gear {stats['defense_equipment']:.1f}"},
            {"name": "Speed", "value": f"{stats['speed']:.1f}", "detail": f"Base {stats['speed_base']:.1f} + technique {stats['speed_technique']:.1f}"},
            {"name": "Treasure Sense", "value": f"{stats['treasure_sense']:.1f}", "detail": "Luck + artifact resonance"},
            {"name": "Fortune Resonance", "value": f"{stats['fortune_resonance']:.1f}%", "detail": "Equipped artifacts"},
            {"name": "Cultivation Efficiency", "value": f"{stats['cultivation_efficiency']:.1f}%", "detail": "Techniques + blessings + Qi flow"},
            {"name": "Breakthrough", "value": f"{breakthrough:.1f}%" if player.cultivation.can_breakthrough() else "Not ready", "detail": "Includes best usable pill"},
        ]

    @Property("QVariantList", notify=stateChanged)
    def equipment(self) -> list[dict]:
        player = self.engine.player
        if not player:
            return []
        labels = {"weapon": "Weapon", "armor": "Robe / Armor", "artifact_1": "Artifact I", "artifact_2": "Artifact II"}
        result = []
        for slot in player.EQUIPMENT_SLOTS:
            item = player.equipment.get(slot)
            result.append({
                "slot": slot, "label": labels[slot], "empty": item is None,
                "name": item.name if item else "Empty", "rarity": item.rarity.value if item else "",
                "color": item.rarity.color if item else "#6F7894",
                "effect": item.effect_description if item else "Equipment slot is empty",
            })
        return result

    @Property("QVariantList", notify=stateChanged)
    def techniques(self) -> list[dict]:
        player = self.engine.player
        if not player:
            return []
        result = []
        for technique in player.techniques:
            move = technique.move
            result.append({
                "id": technique.technique_id,
                "name": technique.name,
                "rarity": technique.rarity.value,
                "color": technique.rarity.color,
                "paths": ", ".join(technique.paths),
                "element": technique.element,
                "concept": technique.concept,
                "philosophy": technique.philosophy,
                "mastery": technique.mastery,
                "masteryProgress": round(technique.mastery_progress, 1),
                "active": technique.technique_id in player.active_technique_ids,
                "passive": technique.passive_summary(),
                "move": move.name if move else "No combat form",
                "moveDetail": f"Power {move.base_power} • Qi {move.qi_cost}" if move else "",
                "roles": ", ".join(move.roles) if move else "passive",
                "effects": ", ".join(row.replace("effect.", "").replace("_", " ") for row in move.effect_modules) if move else "",
                "tells": ", ".join(move.tells) if move else "None",
                "counters": ", ".join(move.counters) if move else "None",
                "requires": ", ".join(move.consumes_tags) if move and move.consumes_tags else "None",
                "produces": ", ".join(move.produces_tags) if move and move.produces_tags else "None",
                "origin": technique.origin,
                "conflict": technique.conflict_element or "None",
                "synergy": technique.synergy_element or "None",
                "drawback": technique.drawback or "None recorded",
                "nextGrowth": technique.next_growth_summary(),
            })
        result.sort(key=lambda row: (not row["active"], -next(t.rarity.rank for t in player.techniques if t.technique_id == row["id"]), row["name"]))
        return result

    # ------------------------------------------------------------------
    # Inventory categories / item lineage
    # ------------------------------------------------------------------
    @Property("QVariantList", notify=stateChanged)
    def inventoryCategories(self) -> list[str]:
        return list(self.INVENTORY_CATEGORIES)

    @Property(str, notify=stateChanged)
    def inventoryCategory(self) -> str:
        return self._inventory_category

    def _item_category(self, item) -> str:
        if item.item_type in {ItemType.WEAPON, ItemType.ARMOR}:
            return "Equipment"
        if item.item_type == ItemType.TECHNIQUE:
            return "Techniques"
        if item.item_type in {ItemType.CULTIVATION_PILL, ItemType.BREAKTHROUGH_PILL}:
            return "Pills"
        if item.item_type == ItemType.ARTIFACT:
            return "Artifacts"
        if item.item_type == ItemType.MATERIAL:
            return "Materials"
        return "Other"

    def _item_row(self, item, player) -> dict:
        usable = item.item_type in {ItemType.CULTIVATION_PILL, ItemType.TECHNIQUE} and item.can_use_at_stage(player.cultivation.stage)
        equippable = item.item_type in {ItemType.WEAPON, ItemType.ARMOR, ItemType.ARTIFACT} and item.can_use_at_stage(player.cultivation.stage)
        return {
            "id": item.item_id,
            "name": item.name,
            "category": self._item_category(item),
            "type": item.item_type.value,
            "rarity": item.rarity.value,
            "rarityRank": item.rarity.rank,
            "color": item.rarity.color,
            "quantity": item.quantity,
            "description": item.description,
            "effect": item.effect_description or "None",
            "secondary": "\n".join(f"• {effect}" for effect in item.secondary_effects) or "None",
            "origin": item.origin or "Unknown",
            "stageRequirement": item.stage_requirement,
            "usable": usable,
            "equippable": equippable,
            "history": "\n".join(
                f"T{row.get('tick', 0)} • {row.get('type', 'event')} • {row.get('owner') or row.get('detail', '')}"
                for row in item.history[-8:]
            ) or "No recorded history yet.",
        }

    @Property("QVariantList", notify=stateChanged)
    def inventoryItems(self) -> list[dict]:
        player = self.engine.player
        if not player:
            return []
        items = list(player.inventory)
        if self._inventory_category != "All":
            items = [item for item in items if self._item_category(item) == self._inventory_category]
        items.sort(key=lambda item: (-item.rarity.rank, item.item_type.value, item.name))
        return [self._item_row(item, player) for item in items]

    @Property("QVariantMap", notify=stateChanged)
    def selectedItem(self) -> dict:
        player = self.engine.player
        if not player or not self._selected_item_name:
            return {}
        item = player.inventory.get_item(self._selected_item_name)
        return self._item_row(item, player) if item else {}

    @Property("QVariantMap", notify=stateChanged)
    def inventorySummary(self) -> dict:
        player = self.engine.player
        if not player:
            return {}
        pity = self.engine.gacha_system.pity_counter
        next_milestone = 10 if pity < 10 else (25 if pity < 25 else 50)
        return {
            "slots": player.inventory.used_slots,
            "maxSlots": player.inventory.max_slots,
            "items": len(player.inventory),
            "pity": pity,
            "nextPityMilestone": next_milestone,
            "eyeReady": self.engine.is_heavenly_eye_available(),
            "category": self._inventory_category,
            "debtDescription": (
                "Heavenly Debt is the Heavenly Eye's pity. Each omen that does not "
                "resolve into a sufficiently rare treasure deepens the debt; at "
                "milestones the Eye raises the minimum rarity of a future omen. "
                "Your current realm still caps the highest treasure fate may reveal."
            ),
        }

    # ------------------------------------------------------------------
    # NPC fates
    # ------------------------------------------------------------------
    @Property("QVariantList", notify=stateChanged)
    def fateCategories(self) -> list[str]:
        return list(self.FATE_CATEGORIES)

    @Property(str, notify=stateChanged)
    def fateCategory(self) -> str:
        return self._fate_category

    @Property("QVariantList", notify=stateChanged)
    def knownNpcs(self) -> list[dict]:
        player = self.engine.player
        if not player:
            return []
        result = []
        archived_ids = set(getattr(player, "archived_npc_ids", []))
        for npc in self.engine.get_known_npcs():
            archived = npc.id in archived_ids
            exceptional = getattr(npc, "fate_rank", 0) >= 2
            category_ok = {
                "Tracked": npc.id in player.tracked_npcs,
                "Living": npc.is_alive and not archived,
                "Exceptional": exceptional and not archived,
                "Dead": (not npc.is_alive) and not archived,
                "Archived": archived,
                "All": True,
            }.get(self._fate_category, True)
            if not category_ok:
                continue
            relationship = self.engine.relationship_manager.get_relationship(self.engine.PLAYER_ID, npc.id)
            travel = getattr(npc, "travel_state", {})
            task = getattr(npc, "current_task", {})
            result.append({
                "id": npc.id, "name": npc.name, "realm": npc.cultivation.get_stage_name(),
                "level": npc.cultivation.sublevel, "progress": round(npc.cultivation.progress, 1),
                "region": self.engine.get_region_name(npc.region_id), "talent": npc.talent, "luck": npc.luck,
                "age": round(npc.exact_age, 1), "lifespan": round(npc.lifespan_years, 1),
                "alive": npc.is_alive, "tracked": npc.id in player.tracked_npcs, "fated": bool(npc.is_fated),
                "fateGrade": getattr(npc, "fate_grade", "Ordinary"), "fateColor": getattr(npc, "fate_color", "#7b879d"),
                "fateRank": getattr(npc, "fate_rank", 0), "archived": archived,
                "relationship": relationship.type.value if relationship else "neutral",
                "relationshipValue": relationship.value if relationship else 0,
                "intent": (travel if travel.get("active") else task).get("intentRu" if self._language == "ru" else "intent", ""),
                "travelling": bool(travel.get("active")),
                "eta": max(0, int(travel.get("arrivalTick", self.engine.current_tick)) - self.engine.current_tick) if travel.get("active") else 0,
                "lod": getattr(npc, "simulation_tier", "known"),
            })
        result.sort(key=lambda row: (not row["tracked"], -row["fateRank"], not row["alive"], row["name"]))
        return result

    @Property("QVariantMap", notify=stateChanged)
    def selectedNpc(self) -> dict:
        if self._selected_npc_id is None:
            return {}
        npc = self.engine.get_npc_by_id(self._selected_npc_id)
        if not npc:
            return {}
        sect_name = "Unaffiliated"
        if npc.sect_id and self.engine.world:
            sect = next((row for row in self.engine.world.sects if row.get("id") == npc.sect_id), None)
            if sect:
                sect_name = sect.get("name", sect_name)
        relationship = self.engine.relationship_manager.get_relationship(self.engine.PLAYER_ID, npc.id)
        travel = dict(getattr(npc, "travel_state", {}) or {})
        task = dict(getattr(npc, "current_task", {}) or {})
        active_intent = travel if travel.get("active") else task
        tracked = bool(self.engine.player and npc.id in self.engine.player.tracked_npcs)
        intent_source = "observed route" if travel.get("active") else "inferred from schedule"
        intent_confidence = 0.82 if travel.get("active") else 0.58
        if relationship and relationship.payoffs().get("informationAccess"):
            intent_source, intent_confidence = "told through trust", 1.0
        belief_rows = sorted(
            [dict(row) for row in getattr(npc, "beliefs", [])],
            key=lambda row: (int(row.get("learnedTick", 0)), float(row.get("confidence", 0.0))), reverse=True,
        )[:6]
        axes = dict(relationship.axes) if relationship else {"trust": 0, "affection": 0, "respect": 0, "fear": 0, "obligation": 0}
        payoffs = relationship.payoffs() if relationship else {"informationAccess": False, "teachingAccess": False, "aidAccess": False}
        scripture = dict(getattr(npc, "primary_scripture", {}) or {})
        if self._language == "ru" and scripture:
            scripture["name"] = scripture.get("nameRu", scripture.get("name", ""))
            scripture["grade"] = scripture.get("gradeRu", scripture.get("grade", ""))
            scripture["realmCeiling"] = scripture.get("realmCeilingRu", scripture.get("realmCeiling", ""))
            scripture["provenance"] = "подтверждённое личное наследие" if npc.authored_core_id else "непроверенная странствующая копия"
        sect_rank = self.engine.world.get_sect_rank(npc) if self.engine.world else "Unaffiliated"
        if npc.sect_id == self.engine.sect_system.verdant_id:
            sect_rank = self.engine.sect_system.membership(npc.id).rank.value.replace("_", " ").title()
        return {
            "id": npc.id, "name": npc.name, "alive": npc.is_alive,
            "age": round(npc.exact_age, 1), "lifespan": round(npc.lifespan_years, 1),
            "deathCause": npc.death_cause or "",
            "fateGrade": getattr(npc, "fate_grade", "Ordinary"), "fateColor": getattr(npc, "fate_color", "#7b879d"),
            "destinyNote": getattr(npc, "destiny_note", ""), "destinySaves": getattr(npc, "destiny_saves", 0),
            "archived": bool(self.engine.player and npc.id in getattr(self.engine.player, "archived_npc_ids", [])),
            "realm": npc.cultivation.get_stage_name(), "level": npc.cultivation.sublevel,
            "progress": round(npc.cultivation.progress, 1), "region": self.engine.get_region_name(npc.region_id),
            "sect": sect_name, "sectRank": sect_rank, "talent": npc.talent, "luck": npc.luck,
            "traits": ", ".join(trait.value for trait in npc.personality_traits) or "Unknown",
            "goals": ", ".join(npc.goals) or "Unknown",
            "action": npc.current_action.value if npc.current_action else "idle",
            "tracked": tracked,
            "fated": bool(npc.is_fated),
            "relationship": relationship.type.value if relationship else "neutral",
            "relationshipValue": relationship.value if relationship else 0,
            "memories": ", ".join(row.get("type", "memory").replace("_", " ") for row in (relationship.memories[-4:] if relationship else [])) or "None yet",
            "techniques": ", ".join(t.name for t in npc.get_active_techniques()) or "None active",
            "role": npc.narrative_role_ru if self._language == "ru" else npc.narrative_role,
            "lod": getattr(npc, "simulation_tier", "known"),
            "intent": active_intent.get("intentRu" if self._language == "ru" else "intent", "No current plan" if self._language != "ru" else "Нет текущего плана"),
            "intentWhy": active_intent.get("why", getattr(npc, "planner_explanation", "")),
            "intentSource": intent_source,
            "intentConfidence": intent_confidence,
            "travelling": bool(travel.get("active")),
            "journey": {
                "origin": travel.get("originName", ""), "destination": travel.get("destinationName", ""),
                "route": travel.get("route", ""), "duration": travel.get("duration", 0),
                "eta": max(0, int(travel.get("arrivalTick", self.engine.current_tick)) - self.engine.current_tick) if travel.get("active") else 0,
                "progress": round(float(travel.get("progress", 0.0)) * 100.0, 1),
                "result": travel.get("result", ""),
            },
            "relationshipAxes": axes,
            "relationshipPayoffs": payoffs,
            "obligations": [dict(row) for row in (relationship.obligations if relationship else [])],
            "beliefs": belief_rows,
            "scripture": scripture,
        }

    @Property("QVariantList", notify=stateChanged)
    def selectedNpcEvents(self) -> list[dict]:
        if self._selected_npc_id is None:
            return []
        events = self.engine.get_npc_events(self._selected_npc_id, NPC_CHRONICLE_VISIBLE_EVENTS * 4)
        events = self.engine.story_system.filter_fate_events(events, self.engine.time_system.speed.value)[-NPC_CHRONICLE_VISIBLE_EVENTS:]
        result = []
        for event in reversed(events):
            tick = int(event.get("tick", 0))
            event_type = event.get("type", "event")
            result.append({
                "id": event.get("id", 0),
                "tick": tick,
                "day": tick // 24 + 1,
                "hour": tick % 24,
                "type": event_type,
                "title": str(event_type).replace("npc_", "").replace("_", " ").title(),
                "message": event.get("message", ""),
            })
        return result

    # ------------------------------------------------------------------
    # Main Chronicle — larger, fewer, causal cards
    # ------------------------------------------------------------------
    def _chronicle_row(self, event: dict) -> dict:
        payload = event.get("data") or {}
        # Procedural events are wrapped as GameEvent.to_dict inside engine event data.
        title = payload.get("title") or str(event.get("type", "event")).replace("_", " ").title()
        inner = payload.get("data") if isinstance(payload.get("data"), dict) else payload
        cause = inner.get("cause") or ""
        target = inner.get("target_name") or inner.get("other_name") or ""
        consequences = inner.get("consequences") or []
        if isinstance(consequences, str):
            consequences = [consequences]
        combat = inner.get("combat") if isinstance(inner, dict) else None
        combat_preview = ""
        if isinstance(combat, dict):
            entries = combat.get("log") or []
            selected = entries[-4:] if len(entries) > 4 else entries
            combat_preview = "\n".join(
                f"T{row.get('turn', '?')}  {row.get('actor', '')} {row.get('action', '')} {row.get('target') or ''} — {row.get('result', '')}"
                for row in selected
            )
        return {
            "id": event.get("id", 0),
            "tick": event.get("tick", 0),
            "day": int(event.get("tick", 0) // 24 + 1),
            "hour": int(event.get("tick", 0) % 24),
            "type": event.get("type", "event"),
            "title": title,
            "message": event.get("message", ""),
            "cause": cause,
            "target": target,
            "consequences": " • ".join(str(value).replace("_", " ") for value in consequences),
            "combatPreview": combat_preview,
            "hasCombat": bool(combat_preview),
            "battleId": int(inner.get("battle_id", 0) or 0) if isinstance(inner, dict) else 0,
        }

    @Property("QVariantList", notify=stateChanged)
    def chronicleEvents(self) -> list[dict]:
        # Newest at the top; cards themselves read naturally top-to-bottom.
        return [self._chronicle_row(event) for event in reversed(self.engine.get_events(CHRONICLE_VISIBLE_EVENTS))]

    @Property("QVariantList", notify=stateChanged)
    def battles(self) -> list[dict]:
        # Battle Observatory belongs to the player's story. NPC-only fights stay
        # in their Fate Chronicles/world simulation rather than flooding this page.
        rows = []
        for battle in reversed(self.engine.get_player_battles()):
            rows.append({
                "id": battle["id"], "day": battle["tick"] // 24 + 1, "hour": battle["tick"] % 24,
                "region": battle["region"], "left": battle["left"]["name"], "right": battle["right"]["name"],
                "turns": battle["turns"], "result": battle["result"], "important": battle.get("important", False),
                "place": battle.get("place") or battle["region"], "objective": battle.get("objective", "defeat"),
            })
        return rows

    @Property("QVariantMap", notify=stateChanged)
    def selectedBattle(self) -> dict:
        if self._selected_battle_id is None:
            battles = self.engine.get_player_battles(1)
            battle = battles[-1] if battles else None
        else:
            battle = self.engine.get_player_battle(self._selected_battle_id)
        if not battle:
            return {}
        log = [
            {
                "turn": row.get("turn", 0), "actor": row.get("actor", ""),
                "action": row.get("action", ""), "target": row.get("target") or "",
                "result": row.get("result", ""), "damage": row.get("damage", 0),
                "ruleId": row.get("ruleId", ""), "breakdown": dict(row.get("breakdown", {}) or {}),
            }
            for row in battle.get("log", [])
        ]
        return {**battle, "log": log}

    @Property("QVariantMap", notify=stateChanged)
    def rebirthState(self) -> dict:
        return self.engine.get_rebirth_state()

    @Property("QVariantMap", notify=stateChanged)
    def debugState(self) -> dict:
        return self.engine.get_debug_state()

    @Property("QVariantList", notify=stateChanged)
    def pastIncarnations(self) -> list[dict]:
        return list(reversed(self.engine.get_past_incarnations()))

    @Property("QVariantMap", notify=stateChanged)
    def latestSituation(self) -> dict:
        return self.engine.get_latest_situation()

    @Property("QVariantList", notify=stateChanged)
    def situationHistory(self) -> list[dict]:
        return list(reversed(self.engine.get_situation_history()))

    @Property("QVariantMap", notify=stateChanged)
    def pendingCombat(self) -> dict:
        return self.engine.get_pending_combat()

    @Property("QVariantMap", notify=stateChanged)
    def pendingStory(self) -> dict:
        return self.engine.get_pending_story(self._language)

    @Property("QVariantMap", notify=stateChanged)
    def pendingPrologue(self) -> dict:
        return self.engine.get_pending_prologue(self._language)

    @Property("QVariantMap", notify=stateChanged)
    def regionalClimax(self) -> dict:
        return self.engine.get_regional_climax(self._language)

    @Property("QVariantMap", notify=stateChanged)
    def secondLifeReport(self) -> dict:
        return dict(self.engine.reedfall_campaign.second_life_report)

    @Property("QVariantList", notify=stateChanged)
    def storyArcs(self) -> list[dict]:
        return self.engine.story_system.summary(self._language)

    @Property("QVariantMap", notify=stateChanged)
    def sectState(self) -> dict:
        return self.engine.get_sect_state(self._language)

    @Property("QVariantList", notify=stateChanged)
    def sectMentors(self) -> list[dict]:
        return self.engine.get_sect_mentors(self._language)

    @Property("QVariantList", notify=stateChanged)
    def scriptureHall(self) -> list[dict]:
        rows = [dict(row) for row in self.engine.get_scripture_hall()]
        if self._language == "ru":
            for row in rows:
                row["name"] = row.get("nameRu", row.get("name", ""))
                row["grade"] = row.get("gradeRu", row.get("grade", ""))
                row["ceiling"] = row.get("ceilingRu", row.get("ceiling", ""))
                row["description"] = row.get("descriptionRu", row.get("description", ""))
        return rows

    @Property("QVariantList", notify=stateChanged)
    def sects(self) -> list[dict]:
        world = self.engine.world
        if not world:
            return []
        result = []
        for sect in world.sects:
            result.append({
                "id": sect.get("id", 0), "name": sect.get("name", "Unknown Sect"),
                "philosophy": sect.get("philosophy", "Unknown"), "speciality": sect.get("speciality", "Unknown"),
                "character": sect.get("character", "Neutral"), "region": self.engine.get_region_name(sect.get("region_id", 0)),
                "reputation": sect.get("reputation", 0), "resources": sect.get("resources_spirit_stones", 0),
                "members": sum(1 for npc in world.npcs if npc.is_alive and npc.sect_id == sect.get("id")),
                "territories": sum(1 for region in world.regions if region.controller_id == sect.get("id")),
                "wars": sum(1 for pair in world.active_wars if sect.get("id") in pair),
                "leader": sect.get("leader_name", "Vacant"),
                "leadershipChanges": sect.get("leadership_changes", 0),
                "transformation": sect.get("transformation", "unresolved"),
            })
        return result

    # ------------------------------------------------------------------
    # QML actions
    # ------------------------------------------------------------------
    @Slot(str)
    def dismissSituation(self, situation_id: str) -> None:
        if self.engine.dismiss_situation(situation_id):
            self.stateChanged.emit()

    @Slot(str)
    def setSpeed(self, speed: str) -> None:
        speed_map = {"paused": TimeSpeed.PAUSED, "x1": TimeSpeed.X1, "x2": TimeSpeed.X2, "x4": TimeSpeed.X4, "x8": TimeSpeed.X8}
        if speed in speed_map:
            changed = self.engine.set_speed(speed_map[speed])
            if not changed:
                self._notify("Time is held by a pending combat decision.", False)
            else:
                self.stateChanged.emit()

    @Slot()
    def toggleDebugCultivation(self) -> None:
        enabled = self.engine.toggle_debug_cultivation()
        self._notify(f"Cultivation ×10 {'enabled' if enabled else 'disabled'}.", True)

    @Slot()
    def toggleDebugImmortality(self) -> None:
        enabled = self.engine.toggle_debug_immortality()
        self._notify(f"Debug immortality {'enabled' if enabled else 'disabled'}.", True)

    @Slot()
    def toggleDebugAutoBreakthrough(self) -> None:
        enabled = self.engine.toggle_debug_auto_breakthrough()
        self._notify(f"Automatic breakthroughs {'enabled' if enabled else 'disabled'}.", True)

    @Slot()
    def debugKillPlayer(self) -> None:
        success, message = self.engine.debug_kill_player()
        self._notify(message, success)

    @Slot()
    def debugForceCombat(self) -> None:
        success, message = self.engine.debug_force_combat_incident()
        self._notify(message, success)

    @Slot(str)
    def respondToCombat(self, choice_id: str) -> None:
        success, message, battle_id = self.engine.respond_to_combat(choice_id)
        if battle_id is not None:
            self._selected_battle_id = int(battle_id)
            self.battleAccepted.emit(int(battle_id))
        self._notify(message, success)

    @Slot(str, str)
    def respondToStory(self, decision_id: str, choice_id: str) -> None:
        success, message = self.engine.respond_to_story(decision_id, choice_id)
        self._notify(message, success)

    @Slot(str)
    def respondToPrologue(self, choice_id: str) -> None:
        success, message = self.engine.respond_to_prologue(choice_id)
        self._notify(message, success)

    @Slot(str)
    def skipPrologue(self, fact_id: str) -> None:
        success, message = self.engine.skip_prologue(fact_id)
        self._notify(message, success)

    @Slot(str, str)
    def resolveRegionalClimax(self, solution_id: str, method_action: str) -> None:
        success, message = self.engine.resolve_regional_climax(solution_id, method_action)
        self._notify(message, success)

    @Slot()
    def acknowledgeSecondLifeReport(self) -> None:
        self.engine.acknowledge_second_life_report()
        self.stateChanged.emit()

    @Slot()
    def petitionSect(self) -> None:
        success, message = self.engine.petition_verdant_reed()
        self._notify(message, success)

    @Slot()
    def evaluateSectAdmission(self) -> None:
        success, message = self.engine.evaluate_sect_admission()
        self._notify(message, success)

    @Slot(str)
    def acceptSectDuty(self, duty_id: str) -> None:
        success, message = self.engine.accept_sect_duty(duty_id)
        self._notify(message, success)

    @Slot()
    def completeSectDuty(self) -> None:
        success, message = self.engine.complete_sect_duty()
        self._notify(message, success)

    @Slot(int)
    def chooseSectMentor(self, npc_id: int) -> None:
        success, message = self.engine.choose_sect_mentor(npc_id)
        self._notify(message, success)

    @Slot(str)
    def studySectScripture(self, scripture_id: str) -> None:
        success, message = self.engine.study_sect_scripture(scripture_id)
        self._notify(message, success)

    @Slot()
    def leaveSect(self) -> None:
        success, message = self.engine.leave_verdant_reed()
        self._notify(message, success)

    @Slot()
    def attemptBreakthrough(self) -> None:
        success, message = self.engine.attempt_player_breakthrough(use_item=True)
        self._notify(message, success)

    @Slot(int)
    def setCultivationSessionHours(self, hours: int) -> None:
        if int(hours) in {2, 4, 8, 12}:
            self._cultivation_session_hours = int(hours)
            self.stateChanged.emit()

    @Slot(str)
    def setCultivationSessionFocus(self, focus: str) -> None:
        if focus in {"progress", "method_state", "insight", "purification", "meridian", "healing"}:
            self._cultivation_session_focus = focus
            self.stateChanged.emit()

    @Slot(str)
    def setCultivationSessionAction(self, action_id: str) -> None:
        self._cultivation_session_action = str(action_id)
        self.stateChanged.emit()

    @Slot()
    def startCultivationSession(self) -> None:
        success, message, _result = self.engine.start_cultivation_session({
            "hours": self._cultivation_session_hours,
            "focus": self._cultivation_session_focus,
            "action_id": self._cultivation_session_action,
        })
        self._notify(message, success)

    @Slot(str)
    def respondCultivationWarning(self, response: str) -> None:
        success, message, _result = self.engine.respond_to_cultivation_warning(response)
        self._notify(message, success)

    @Slot(str, str)
    def chooseCultivationNode(self, node_id: str, option_id: str) -> None:
        success, message = self.engine.choose_cultivation_method_node(node_id, option_id)
        self._notify(message, success)

    @Slot(str)
    def setBreakthroughApproach(self, approach: str) -> None:
        if approach in {"safe", "balanced", "desperate"}:
            self._breakthrough_approach = approach
            self.stateChanged.emit()

    @Slot()
    def prepareBreakthrough(self) -> None:
        success, message, _preview = self.engine.prepare_player_breakthrough(self._breakthrough_approach)
        self._notify(message, success)

    @Slot(str)
    def setCombatPolicy(self, policy: str) -> None:
        success, message = self.engine.set_player_combat_policy(policy)
        self._notify(message, success)

    @Slot()
    def observeFate(self) -> None:
        items = self.engine.perform_gacha(count=1)
        if items:
            self._selected_item_name = items[0].name
            self._notify(f"The Heavenly Eye revealed {items[0].name}.", True)
        else:
            self._notify(self.engine.heavenly_eye_status(), False)

    @Slot(int)
    def selectRegion(self, region_id: int) -> None:
        self._selected_region_id = int(region_id)
        self.stateChanged.emit()

    @Slot(int)
    def selectPlace(self, place_id: int) -> None:
        place = self.engine.get_place(place_id)
        if not place:
            return
        self._selected_place_id = place.id
        self._selected_region_id = place.region_id
        self.stateChanged.emit()

    @Slot(int)
    def travelToPlace(self, place_id: int) -> None:
        success, message = self.engine.travel_player_to_place(place_id)
        self._notify(message, success)

    @Slot(int, str)
    def buyShopItem(self, place_id: int, item_key: str) -> None:
        success, message = self.engine.buy_shop_item(place_id, item_key)
        self._notify(message, success)

    @Slot(int)
    def sellCommonJunk(self, place_id: int) -> None:
        success, message = self.engine.sell_common_junk(place_id)
        self._notify(message, success)

    @Slot(int, str, str)
    def acquireResourceRoute(self, place_id: int, resource_id: str, route_id: str) -> None:
        success, message = self.engine.acquire_resource_route(place_id, resource_id, route_id)
        self._notify(message, success)

    @Slot(str)
    def acceptQuest(self, quest_id: str) -> None:
        success, message = self.engine.accept_place_quest(quest_id)
        self._notify(message, success)

    @Slot(str, str)
    def resolveQuest(self, quest_id: str, approach_id: str) -> None:
        success, message = self.engine.resolve_place_quest(quest_id, approach_id)
        self._notify(message, success)

    @Slot(str)
    def claimQuest(self, quest_id: str) -> None:
        success, message = self.engine.claim_place_quest(quest_id)
        self._notify(message, success)

    @Slot()
    def refineCultivationMethod(self) -> None:
        success, message = self.engine.refine_player_cultivation_method()
        self._notify(message, success)

    @Slot(int)
    def selectNpc(self, npc_id: int) -> None:
        self._selected_npc_id = int(npc_id)
        self.stateChanged.emit()

    @Slot()
    def toggleSelectedNpcTracking(self) -> None:
        if self._selected_npc_id is None:
            return
        tracked = self.engine.toggle_track_npc(self._selected_npc_id)
        self._notify("Fate is now tracked." if tracked else "Fate removed from tracking.", True)

    @Slot(str)
    def setPlayerActivity(self, activity: str) -> None:
        success, message = self.engine.set_player_activity(activity)
        self._notify(message, success)

    @Slot(int)
    def travelToRegion(self, region_id: int) -> None:
        success, message = self.engine.travel_player_to_region(region_id)
        self._notify(message, success)

    @Slot(str)
    def setFateCategory(self, category: str) -> None:
        if category in self.FATE_CATEGORIES:
            self._fate_category = category
            self.stateChanged.emit()

    @Slot()
    def toggleSelectedNpcArchived(self) -> None:
        if self._selected_npc_id is None or not self.engine.player:
            return
        archived = self._selected_npc_id in self.engine.player.archived_npc_ids
        success = self.engine.archive_npc(self._selected_npc_id, archived=not archived)
        self._notify("Fate archived." if not archived else "Fate restored.", success)

    @Slot(int)
    def selectBattle(self, battle_id: int) -> None:
        battle = self.engine.get_player_battle(int(battle_id))
        self._selected_battle_id = int(battle_id) if battle else None
        self.stateChanged.emit()

    @Slot(str, str, str)
    def completeRebirth(self, perk_id: str, technique_id: str, item_name: str) -> None:
        success, message = self.engine.complete_rebirth(perk_id, technique_id, item_name)
        if success and self.engine.player:
            self._selected_region_id = self.engine.player.region_id
            self._selected_place_id = self.engine.player.current_place_id
            self._selected_npc_id = None
            self._rebirth_snapshot_emitted = False
        self._notify(message, success)

    @Slot(str)
    def setInventoryCategory(self, category: str) -> None:
        if category not in self.INVENTORY_CATEGORIES:
            return
        self._inventory_category = category
        visible_names = {row["name"] for row in self.inventoryItems}
        if self._selected_item_name not in visible_names:
            self._selected_item_name = next(iter(visible_names), None)
        self.stateChanged.emit()

    @Slot(str)
    def selectItem(self, item_name: str) -> None:
        self._selected_item_name = item_name
        self.stateChanged.emit()

    @Slot(str)
    def useItem(self, item_name: str) -> None:
        success, message = self.engine.use_player_item(item_name)
        if success and self._selected_item_name == item_name and not self.engine.player.inventory.get_item(item_name):
            self._selected_item_name = None
        self._notify(message, success)

    @Slot(str)
    def equipItem(self, item_name: str) -> None:
        success, message = self.engine.equip_player_item(item_name)
        if success and self._selected_item_name == item_name and not self.engine.player.inventory.get_item(item_name):
            self._selected_item_name = None
        self._notify(message, success)

    @Slot(str)
    def unequipSlot(self, slot: str) -> None:
        success, message = self.engine.unequip_player_item(slot)
        self._notify(message, success)

    @Slot(str)
    def activateTechnique(self, technique_id: str) -> None:
        success, message = self.engine.activate_player_technique(technique_id)
        self._notify(message, success)

    @Slot(str)
    def deactivateTechnique(self, technique_id: str) -> None:
        success, message = self.engine.deactivate_player_technique(technique_id)
        self._notify(message, success)
