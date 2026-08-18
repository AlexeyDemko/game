"""Finite slice economy with provenance, ownership and reservations.

M4 deliberately models a small number of meaningful lots instead of pretending
to be a global economy.  A resource shown in a market or promised by a task is
always backed by one of these lots.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Optional

from core.ids import new_instance_id


@dataclass(frozen=True)
class ResourceDefinition:
    definition_id: str
    item_key: str
    name: str
    name_ru: str
    resource_class: str
    base_value: int
    desired_stock: int
    capacity: int
    cycle_days: int
    source_kinds: tuple[str, ...]
    source_elements: tuple[str, ...] = ()
    critical: bool = False
    routes: tuple[str, ...] = ("market", "work_share", "direct_gather")


RESOURCE_DEFINITIONS: dict[str, ResourceDefinition] = {
    row.definition_id: row for row in (
        ResourceDefinition("resource.spirit_stone.basic", "basic_spirit_stone", "Basic Spirit Stone", "Осколок духовного камня", "currency", 1, 80, 18, 2, ("city", "settlement", "sect")),
        ResourceDefinition("resource.bitter_reed", "bitter_reed", "Bitter Reed", "Горький тростник", "medicinal", 2, 12, 8, 3, ("settlement", "danger"), ("Water", "Wood")),
        ResourceDefinition("resource.clean_river_water", "clean_river_water", "Clean River Water", "Чистая речная вода", "supply", 1, 18, 12, 2, ("settlement", "landmark"), ("Water",)),
        ResourceDefinition("resource.moon_dew", "moon_dew", "Moon Dew", "Лунная роса", "essence", 9, 3, 3, 9, ("landmark", "danger"), ("Water",), True, ("market", "garden_work", "night_harvest", "favor")),
        ResourceDefinition("resource.marsh_resin", "marsh_resin", "Marsh Resin", "Болотная смола", "craft", 3, 10, 6, 4, ("settlement", "danger"), ("Wood", "Water")),
        ResourceDefinition("resource.five_color_essence", "five_color_essence", "Five-Color Essence", "Пятицветная эссенция", "essence", 10, 3, 2, 10, ("landmark", "sect"), (), True, ("market", "array_service", "ruin_salvage", "favor")),
        ResourceDefinition("resource.wood_sap_essence", "wood_sap_essence", "Wood Sap Essence", "Эссенция древесного сока", "essence", 4, 8, 5, 5, ("settlement", "landmark"), ("Wood",)),
        ResourceDefinition("resource.ember_pearl", "ember_pearl", "Ember Pearl", "Жемчужина угольного жара", "essence", 5, 7, 4, 6, ("danger", "landmark"), ("Fire",)),
        ResourceDefinition("resource.loam_heart", "loam_heart", "Loam Heart", "Сердце плодородной земли", "essence", 4, 8, 5, 5, ("settlement", "danger"), ("Earth",)),
        ResourceDefinition("resource.refined_iron_sand", "refined_iron_sand", "Refined Iron Sand", "Очищенный железный песок", "temper", 8, 4, 4, 7, ("danger", "sect"), ("Metal",), True, ("market", "quarry_shift", "tailings_gather", "smuggler")),
        ResourceDefinition("resource.deepwater_pearl", "deepwater_pearl", "Deepwater Pearl", "Глубоководная жемчужина", "essence", 6, 6, 3, 7, ("danger", "landmark"), ("Water",)),
        ResourceDefinition("resource.common_iron_ore", "common_iron_ore", "Common Iron Ore", "Обычная железная руда", "ore", 2, 14, 9, 3, ("danger",), ("Metal",)),
        ResourceDefinition("resource.brace_timber", "brace_timber", "Brace Timber", "Распорная древесина", "supply", 3, 12, 7, 4, ("settlement",), ("Wood",)),
        ResourceDefinition("resource.burrow_beast_hide", "burrow_beast_hide", "Burrow Beast Hide", "Шкура норного зверя", "beast", 5, 6, 3, 7, ("danger",), ("Earth",)),
        ResourceDefinition("resource.burrow_beast_marrow", "burrow_beast_marrow", "Burrow Beast Marrow", "Костный мозг норного зверя", "beast", 8, 4, 2, 9, ("danger",), ("Earth",)),
        ResourceDefinition("resource.cooling_moss", "cooling_moss", "Cooling Moss", "Охлаждающий мох", "medicinal", 3, 10, 6, 4, ("danger", "landmark"), ("Water", "Wood")),
        ResourceDefinition("resource.array_ink", "array_ink", "Array Ink", "Тушь для формаций", "craft", 5, 8, 4, 6, ("city", "sect", "settlement")),
        ResourceDefinition("resource.storm_glass", "storm_glass", "Storm Glass", "Грозовое стекло", "essence", 7, 5, 2, 8, ("landmark", "danger"), ("Metal", "Water")),
    )
}


@dataclass
class StockLot:
    lot_id: str
    resource_id: str
    quantity: int
    quality: float
    origin_place_id: int
    producer_id: str
    owner_id: str
    created_tick: int
    market_place_id: Optional[int] = None
    state: str = "Owned"
    reservations: dict[str, int] = field(default_factory=dict)
    history: list[dict] = field(default_factory=list)

    @property
    def reserved_quantity(self) -> int:
        return sum(max(0, int(value)) for value in self.reservations.values())

    @property
    def free_quantity(self) -> int:
        return max(0, self.quantity - self.reserved_quantity)


@dataclass
class ProducerState:
    producer_id: str
    resource_id: str
    place_id: int
    owner_id: str
    capacity: int
    cycle_days: int
    condition: float = 1.0
    next_tick: int = 0
    produced_total: int = 0


@dataclass
class ConsumerDemand:
    demand_id: str
    resource_id: str
    place_id: int
    quantity: int
    cadence_days: int
    next_tick: int
    unmet: int = 0


@dataclass
class TradeRoute:
    route_id: str
    resource_id: str
    origin_place_id: int
    market_place_id: int
    risk: float
    cadence_days: int
    next_tick: int
    open: bool = True


class EconomySystem:
    """Authoritative ledger for the vertical-slice material economy."""

    def __init__(self):
        self.lots: list[StockLot] = []
        self.producers: dict[str, ProducerState] = {}
        self.demands: list[ConsumerDemand] = []
        self.routes: list[TradeRoute] = []
        self.market_place_ids: list[int] = []
        self.market_treasury: dict[int, int] = {}
        self.last_day = -1
        self.shortages: list[dict] = []

    @staticmethod
    def definition(resource_id: str) -> ResourceDefinition:
        return RESOURCE_DEFINITIONS[resource_id]

    def initialize(self, world, current_tick: int = 0) -> None:
        self.__init__()
        if not world or not world.places:
            return
        markets = [p for p in world.places if p.kind in {"city", "settlement"} and "Shop" in p.services]
        if not markets:
            markets = [p for p in world.places if p.kind in {"city", "settlement"}]
        self.market_place_ids = [p.id for p in markets[:3]]
        self.market_treasury = {place_id: 140 for place_id in self.market_place_ids}
        non_currency = [row for row in RESOURCE_DEFINITIONS.values() if row.resource_class != "currency"]
        for index, definition in enumerate(non_currency):
            source = self._choose_source(world.places, definition, index)
            producer_id = f"producer.{definition.definition_id.split('.')[-1]}.{source.stable_id}"
            producer = ProducerState(
                producer_id, definition.definition_id, source.id, f"owner:{source.stable_id}",
                definition.capacity, definition.cycle_days,
                next_tick=current_tick + definition.cycle_days * 24,
            )
            self.producers[producer_id] = producer
            quantities = [1] * definition.capacity if definition.critical else [definition.capacity]
            for quantity in quantities:
                self._create_lot(producer, quantity, current_tick)
            if self.market_place_ids:
                market_id = self.market_place_ids[index % len(self.market_place_ids)]
                route = TradeRoute(
                    f"route.{producer_id}.{market_id}", definition.definition_id,
                    source.id, market_id, 0.04 + (index % 5) * 0.025,
                    max(2, definition.cycle_days), current_tick + max(2, definition.cycle_days) * 24,
                )
                self.routes.append(route)
                self._list_at_market(definition.definition_id, market_id, 1 if definition.critical else max(1, definition.capacity // 2))

        # Critical stocks exist before the player has a method. Some already
        # have competing obligations, demonstrating that free stock != total.
        self.reserve_resource("resource.moon_dew", 1, "need.reedfall_healer")
        self.reserve_resource("resource.moon_dew", 1, "contract.sect_admission")
        self.reserve_resource("resource.five_color_essence", 1, "need.observatory_regulator")
        self.reserve_resource("resource.refined_iron_sand", 1, "need.quarry_braces")
        demand_specs = (
            ("demand.healer.reed", "resource.bitter_reed", 2, 4),
            # Dew deliberately oscillates between tight stock and recovery so
            # the 90-day slice demonstrates a real, non-permanent shortage.
            ("demand.healer.dew", "resource.moon_dew", 2, 5),
            ("demand.quarry.timber", "resource.brace_timber", 2, 5),
            ("demand.array.ink", "resource.array_ink", 1, 8),
        )
        for index, (demand_id, resource_id, quantity, cadence) in enumerate(demand_specs):
            place_id = self.market_place_ids[index % len(self.market_place_ids)] if self.market_place_ids else world.places[0].id
            self.demands.append(ConsumerDemand(demand_id, resource_id, place_id, quantity, cadence, current_tick + cadence * 24))

    def _choose_source(self, places: Iterable, definition: ResourceDefinition, offset: int):
        candidates = [p for p in places if p.kind in definition.source_kinds]
        if not candidates:
            candidates = list(places)
        if definition.source_elements:
            # Region elements are not duplicated on place state. The stable
            # rotation still spreads sources rather than creating universal hubs.
            offset += sum(ord(char) for char in "".join(definition.source_elements))
        return candidates[offset % len(candidates)]

    def _create_lot(self, producer: ProducerState, quantity: int, tick: int) -> StockLot:
        lot = StockLot(
            new_instance_id("lot"), producer.resource_id, max(1, int(quantity)), 0.82 + (producer.produced_total % 4) * 0.05,
            producer.place_id, producer.producer_id, producer.owner_id, int(tick),
            history=[{"tick": int(tick), "type": "Produced", "owner": producer.owner_id, "placeId": producer.place_id}],
        )
        producer.produced_total += lot.quantity
        self.lots.append(lot)
        return lot

    def _eligible_free_lots(self, resource_id: str, market_place_id: Optional[int] = None) -> list[StockLot]:
        return [lot for lot in self.lots if lot.resource_id == resource_id and lot.state not in {"Consumed", "Stolen"}
                and lot.free_quantity > 0 and (market_place_id is None or lot.market_place_id == market_place_id)]

    def _list_at_market(self, resource_id: str, market_place_id: int, quantity: int) -> int:
        moved = 0
        for lot in self._eligible_free_lots(resource_id):
            if lot.market_place_id is not None or moved >= quantity:
                continue
            available = min(lot.free_quantity, quantity - moved)
            transferred = self._split_transfer(lot, available, lot.owner_id, "Listed", market_place_id)
            moved += transferred.quantity
        return moved

    def _split_transfer(self, lot: StockLot, quantity: int, owner_id: str, state: str, market_id: Optional[int] = None) -> StockLot:
        quantity = min(max(1, int(quantity)), lot.free_quantity)
        if quantity == lot.quantity and not lot.reservations:
            moved = lot
        else:
            lot.quantity -= quantity
            moved = StockLot(
                new_instance_id("lot"), lot.resource_id, quantity, lot.quality,
                lot.origin_place_id, lot.producer_id, owner_id, lot.created_tick,
                history=list(lot.history),
            )
            self.lots.append(moved)
        moved.owner_id = owner_id
        moved.state = state
        moved.market_place_id = market_id
        moved.history.append({"tick": self.last_day * 24, "type": state, "owner": owner_id, "placeId": market_id})
        return moved

    def reserve_resource(self, resource_id: str, quantity: int, reservation_id: str, prefer_place_id: Optional[int] = None) -> bool:
        if self.reserved_quantity(reservation_id) >= quantity:
            return True
        candidates = self._eligible_free_lots(resource_id)
        candidates.sort(key=lambda row: (row.origin_place_id != prefer_place_id, row.market_place_id is not None, row.created_tick))
        if sum(lot.free_quantity for lot in candidates) < quantity:
            return False
        remaining = quantity
        for lot in candidates:
            take = min(remaining, lot.free_quantity)
            lot.reservations[reservation_id] = lot.reservations.get(reservation_id, 0) + take
            lot.state = "Reserved"
            lot.history.append({"tick": self.last_day * 24, "type": "Reserved", "reservation": reservation_id, "quantity": take})
            remaining -= take
            if remaining <= 0:
                return True
        return False

    def reserved_quantity(self, reservation_id: str) -> int:
        return sum(lot.reservations.get(reservation_id, 0) for lot in self.lots)

    def release_reservation(self, reservation_id: str) -> None:
        for lot in self.lots:
            if reservation_id in lot.reservations:
                lot.reservations.pop(reservation_id, None)
                lot.state = "Listed" if lot.market_place_id is not None else "Owned"

    def claim_reservation(self, reservation_id: str, owner_id: str, tick: int) -> list[StockLot]:
        claimed: list[StockLot] = []
        for lot in list(self.lots):
            quantity = lot.reservations.pop(reservation_id, 0)
            if quantity <= 0:
                continue
            lot.quantity -= quantity
            moved = StockLot(
                new_instance_id("lot"), lot.resource_id, quantity, lot.quality,
                lot.origin_place_id, lot.producer_id, owner_id, lot.created_tick,
                state="Transferred", history=list(lot.history),
            )
            moved.history.append({"tick": int(tick), "type": "Transferred", "owner": owner_id, "reservation": reservation_id})
            self.lots.append(moved)
            claimed.append(moved)
            if lot.quantity <= 0:
                self.lots.remove(lot)
            else:
                lot.state = "Reserved" if lot.reservations else ("Listed" if lot.market_place_id is not None else "Owned")
        return claimed

    def quote(self, place_id: int, resource_id: str) -> dict:
        definition = self.definition(resource_id)
        lots = self._eligible_free_lots(resource_id, int(place_id))
        free = sum(row.free_quantity for row in lots)
        desired = max(1, definition.desired_stock)
        scarcity = max(-0.5, min(2.0, (desired - free) / desired))
        route_risks = [r.risk for r in self.routes if r.resource_id == resource_id and r.market_place_id == int(place_id)]
        route_risk = sum(route_risks) / len(route_risks) if route_risks else 0.18
        quality = sum(row.quality * row.free_quantity for row in lots) / free if free else 1.0
        price = max(1, int(math.ceil(definition.base_value * (1.0 + 0.55 * scarcity + route_risk + max(0.0, quality - 1.0)))))
        access_reason = "" if free > 0 else "No free lot: stock is absent, reserved, or still at its source."
        origin_ids = sorted({row.origin_place_id for row in lots})
        route = next((r for r in self.routes if r.resource_id == resource_id and r.market_place_id == int(place_id)), None)
        return {
            "resourceId": resource_id, "key": definition.item_key, "name": definition.name,
            "nameRu": definition.name_ru, "price": price, "quantity": free,
            "available": free > 0, "description": f"{definition.resource_class.title()} · finite owned stock",
            "originPlaceIds": origin_ids, "owner": lots[0].owner_id if lots else "",
            "nextRestock": max(0, ((route.next_tick - self.last_day * 24) // 24)) if route else None,
            "reasons": [
                f"Base value {definition.base_value}", f"Scarcity {scarcity:+.2f}",
                f"Route risk +{route_risk:.2f}", f"Free / desired {free}/{desired}",
            ],
            "accessReason": access_reason, "routes": self.acquisition_routes(resource_id),
        }

    def market_stock(self, place_id: int) -> list[dict]:
        resource_ids = sorted(
            {lot.resource_id for lot in self.lots if lot.market_place_id == int(place_id) and lot.state not in {"Consumed", "Stolen"}}
            | {route.resource_id for route in self.routes if route.market_place_id == int(place_id)}
        )
        return [self.quote(place_id, resource_id) for resource_id in resource_ids]

    def purchase(self, place_id: int, resource_id: str, quantity: int, buyer_id: str, tick: int) -> tuple[bool, str, list[StockLot], int]:
        quote = self.quote(place_id, resource_id)
        quantity = max(1, int(quantity))
        if quote["quantity"] < quantity:
            return False, quote["accessReason"] or "The seller lacks free stock.", [], 0
        total = quote["price"] * quantity
        moved: list[StockLot] = []
        remaining = quantity
        for lot in self._eligible_free_lots(resource_id, place_id):
            take = min(remaining, lot.free_quantity)
            transfer = self._split_transfer(lot, take, buyer_id, "Transferred", None)
            transfer.history[-1]["tick"] = int(tick)
            moved.append(transfer)
            remaining -= take
            if remaining <= 0:
                break
        self.market_treasury[int(place_id)] = self.market_treasury.get(int(place_id), 0) + total
        return True, f"Transferred {quantity} existing lot(s).", moved, total

    def acquisition_routes(self, resource_id: str) -> list[dict]:
        definition = self.definition(resource_id)
        labels = {
            "market": ("Market purchase", "Buy a free seller-owned lot; scarcity changes price."),
            "work_share": ("Work for a share", "Help the producer and negotiate part of the next yield."),
            "direct_gather": ("Direct gathering", "Travel to the source in its harvest window."),
            "garden_work": ("Garden work", "Treat the garden or harvest under its owner's permission."),
            "night_harvest": ("Night harvest", "Risk an illegal runoff harvest before dawn."),
            "favor": ("Call in a favor", "Ask an owner to reallocate a real reserved lot."),
            "array_service": ("Array service", "Repair a regulator in exchange for diagnostic material."),
            "ruin_salvage": ("Ruin salvage", "Recover finite residue from a dangerous formation."),
            "quarry_shift": ("Quarry shift", "Complete a dangerous extraction or bracing shift."),
            "tailings_gather": ("Tailings gathering", "Sort low-quality grains at the mine source."),
            "smuggler": ("Smuggler", "Buy stolen stock with provenance and legal risk."),
        }
        free_market = sum(lot.free_quantity for lot in self.lots if lot.resource_id == resource_id and lot.market_place_id is not None)
        routes = []
        for route_id in definition.routes:
            label, detail = labels.get(route_id, (route_id.replace("_", " ").title(), "A world-state acquisition route."))
            routes.append({"id": route_id, "name": label, "description": detail, "available": route_id != "market" or free_market > 0})
        return routes

    def source_routes(self, place_id: int, current_tick: int) -> list[dict]:
        rows = []
        for producer in self.producers.values():
            if producer.place_id != int(place_id):
                continue
            definition = self.definition(producer.resource_id)
            for route in self.acquisition_routes(producer.resource_id):
                if route["id"] in {"market", "favor", "smuggler"}:
                    continue
                available = route["available"]
                reason = ""
                if route["id"] == "night_harvest" and not (int(current_tick) % 24 <= 5 or int(current_tick) % 24 >= 20):
                    available = False
                    reason = "Moon residue can only be gathered at night or before dawn."
                rows.append({
                    **route, "available": available, "reason": reason,
                    "resourceId": definition.definition_id, "resourceName": definition.name,
                    "resourceNameRu": definition.name_ru, "sourcePlaceId": producer.place_id,
                    "producerCondition": round(producer.condition * 100.0, 1),
                })
        return rows

    def acquire_at_source(
        self, place_id: int, resource_id: str, route_id: str,
        owner_id: str, tick: int,
    ) -> tuple[bool, str, list[StockLot], int]:
        definition = self.definition(resource_id)
        producer = self.producer_for(resource_id)
        if not producer or producer.place_id != int(place_id) or route_id not in definition.routes or route_id == "market":
            return False, "This route does not exist at the current source.", [], 0
        allowed = next((row for row in self.source_routes(place_id, tick) if row["resourceId"] == resource_id and row["id"] == route_id), None)
        if not allowed or not allowed["available"]:
            return False, (allowed or {}).get("reason") or "This acquisition window is closed.", [], 0

        labor_routes = {"work_share", "garden_work", "array_service", "quarry_shift"}
        gather_routes = {"direct_gather", "night_harvest", "ruin_salvage", "tailings_gather"}
        if route_id in labor_routes:
            free = [lot for lot in self._eligible_free_lots(resource_id) if lot.market_place_id is None and lot.owner_id == producer.owner_id]
            if not free:
                return False, "The producer has no free yield to share; wait for the next cycle.", [], 0
            moved = self._split_transfer(free[0], 1, owner_id, "Transferred", None)
            moved.history[-1].update({"tick": int(tick), "route": route_id, "detail": "work share"})
            producer.condition = min(1.15, producer.condition + 0.03)
            return True, "Labor completed; the owner transferred one existing lot as your share.", [moved], 8
        if route_id in gather_routes:
            # This is a declared ecological harvest from the producer node, not
            # a quest reward. It borrows future capacity and degrades the node.
            harvested = self._create_lot(producer, 1, tick)
            harvested.owner_id = owner_id
            harvested.state = "Harvested"
            harvested.history.append({"tick": int(tick), "type": "Harvested", "owner": owner_id, "route": route_id})
            producer.condition = max(0.45, producer.condition - (0.12 if route_id in {"night_harvest", "ruin_salvage"} else 0.07))
            producer.next_tick += 24
            return True, "You harvested one declared source lot; future yield and source condition fell.", [harvested], 6
        return False, "This social acquisition route is known but not yet available without an NPC relationship.", [], 0

    def _consume(self, resource_id: str, quantity: int, demand_id: str, tick: int) -> int:
        consumed = 0
        for lot in self._eligible_free_lots(resource_id):
            if consumed >= quantity:
                break
            take = min(quantity - consumed, lot.free_quantity)
            moved = self._split_transfer(lot, take, demand_id, "Consumed", None)
            moved.history[-1]["tick"] = int(tick)
            consumed += take
        return consumed

    def update_day(self, tick: int) -> list[dict]:
        day = int(tick) // 24
        if day <= self.last_day:
            return []
        self.last_day = day
        events: list[dict] = []
        for producer in self.producers.values():
            if tick < producer.next_tick:
                continue
            season = 0.72 + 0.28 * (1.0 + math.sin((day % 90) / 90.0 * math.tau)) / 2.0
            quantity = max(1, int(round(producer.capacity * producer.condition * season)))
            self._create_lot(producer, quantity, tick)
            producer.next_tick = tick + producer.cycle_days * 24
            events.append({"type": "production", "resourceId": producer.resource_id, "quantity": quantity, "placeId": producer.place_id})
        for route in self.routes:
            if not route.open or tick < route.next_tick:
                continue
            moved = self._list_at_market(route.resource_id, route.market_place_id, 1)
            route.next_tick = tick + route.cadence_days * 24
            if moved:
                events.append({"type": "shipment", "resourceId": route.resource_id, "quantity": moved, "placeId": route.market_place_id})
        for demand in self.demands:
            if tick < demand.next_tick:
                continue
            consumed = self._consume(demand.resource_id, demand.quantity, demand.demand_id, tick)
            missing = demand.quantity - consumed
            demand.unmet = max(0, demand.unmet + missing - (1 if not missing else 0))
            demand.next_tick = tick + demand.cadence_days * 24
            if missing:
                shortage = {"tick": tick, "demandId": demand.demand_id, "resourceId": demand.resource_id, "missing": missing}
                self.shortages.append(shortage)
                events.append({"type": "shortage", **shortage})
        return events

    def total_quantity(self, resource_id: str, include_consumed: bool = False) -> int:
        return sum(lot.quantity for lot in self.lots if lot.resource_id == resource_id and (include_consumed or lot.state != "Consumed"))

    def free_quantity(self, resource_id: str) -> int:
        return sum(lot.free_quantity for lot in self._eligible_free_lots(resource_id))

    def producer_for(self, resource_id: str) -> Optional[ProducerState]:
        return next((row for row in self.producers.values() if row.resource_id == resource_id), None)
