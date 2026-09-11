"""Три лёгких фракционных контекста, собранных из уже существующего мира.

Фракция здесь — не государство и не экономика. Это группа людей, которая уже
работает в тех местах, где герой и так бывает: речная артель, каменное
товарищество и секта на горе. Она нужна ровно постольку, поскольку меняет
решение — цену занятия, доступ к месту, поведение знакомого человека или
появившийся случай.

Истина и знание разделены жёстко. В `FactionRuntime` лежит то, что есть в мире;
в проекцию попадает только то, что герой наблюдал сам: место, где он работал,
человек, с которым он имел дело, или последствие, которое он пережил.

Отношение — не декоративная шкала. Оно меняется только именованными причинами,
каждая из которых записывается вместе с `cause_id`, и участвует в двух разных
решениях у каждой фракции: доступ к делам и поведение мира вокруг них.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from core.mecultivate import prototype_content as content

# Пороги отношения. Ниже HOSTILE группа отказывает в своих лучших делах, выше
# TRUSTED — платит больше и пускает дальше.
HOSTILE = -3
TRUSTED = 3
STANDING_MIN = -6
STANDING_MAX = 6

# Насколько выгоднее работать на своих. Числа маленькие намеренно: фракция
# должна менять решение, а не заменять собой прогрессию мастерства.
TRUSTED_SUPPLY_BONUS = 0.15
TRUSTED_COST_DISCOUNT = 8


@dataclass(frozen=True)
class FactionDefinition:
    definition_id: str
    name: str
    public_sign: str
    summary: str
    # Места, которые принадлежат группе целиком. Общие адреса вроде
    # Нефритовой Переправы сюда не входят: там владельца определяет только
    # явный список дел.
    place_ids: tuple[str, ...]
    shared_place_ids: tuple[str, ...]
    mastery_ids: tuple[str, ...]
    # Дела, названные поимённо. `gated_activities` — подмножество этого списка.
    owned_activities: tuple[str, ...]
    gated_activities: tuple[str, ...]
    interest_opportunities: tuple[str, ...]
    interest: str
    conflict: str
    rival_id: str = ""


FACTIONS: tuple[FactionDefinition, ...] = (
    FactionDefinition(
        "river_guild", "Речная артель",
        "Двойной узел на канате и одинаковые смолёные короба у всех лодок.",
        "В артель входят лодочники Заводи, перевозчики Тихого Брода и городские грузчики. "
        "Они распределяют перевозы и подряды на речные грузы.",
        ("reed_bay", "quiet_ford"),
        ("rivergate_city",),
        ("riverwork", "fordcraft"),
        ("city_guild_surety",),
        ("reed_upper_wharf", "ford_guide_convoy"),
        ("road_cache",),
        "Сохранить контроль над перевозами и оплатой речных грузов.",
        "Каменное товарищество использует собственные обозы и лишает артель части подрядов.",
        rival_id="stone_company",
    ),
    FactionDefinition(
        "stone_company", "Каменное товарищество",
        "Клеймо в виде трёх клиньев на плитах и на бортах телег.",
        "Товарищество объединяет Каменоломню Серых Плит и возчиков, доставляющих камень в город. "
        "Оно строит дороги и старается перевозить груз без речных посредников.",
        ("grey_quarry",),
        ("rivergate_city",),
        ("stonework",),
        ("city_caravan_contract", "city_caravan_master"),
        ("quarry_road_stones", "city_caravan_contract"),
        ("quarry_mount", "abandoned_kiln"),
        "Перевозить камень собственными обозами и получать городские дорожные подряды.",
        "Артель требует плату за переправы, поэтому товарищество ищет сухопутные обходы.",
        rival_id="river_guild",
    ),
    FactionDefinition(
        "cloud_step_sect", "Секта Облачной Ступени",
        "Серая лента на рукаве и посох, окованный снизу.",
        "Горная школа принимает мирских во внешний двор после испытания. "
        "Старшие следят за связями учеников и бывших членов школы.",
        ("cloud_step_sect",),
        (),
        (),
        (),
        ("sect_request_entry", "sect_study_qi_steps", "sect_temper_cloud_stairs"),
        ("ruined_monastery", "iron_grove"),
        "Принимать способных путников во внешний двор до того, как они свяжутся с другой школой.",
        "Бывшие ученики живут в провинции и публично оспаривают решения старших.",
    ),
)

_BY_ID = {row.definition_id: row for row in FACTIONS}

# Кто с кем связан. Ло Жань намеренно не привязан: он никому не должен, и это
# делает его выбор в мире другим.
ACTOR_FACTIONS: dict[str, str] = {
    "he_qiu": "river_guild",
    "sun_lei": "stone_company",
    "wei_jing": "cloud_step_sect",
}

# Кто у какой группы в ссоре. Изгнанник остаётся изгнанником: школа помнит
# именно его, а не «кого-нибудь знакомого».
FACTION_ESTRANGED: dict[str, str] = {"cloud_step_sect": "wei_jing"}

# Наблюдаемые факты. Каждый открывается настоящим событием, а не начислением.
FACT_TITLES: dict[str, str] = {
    "sign": "Как их узнать",
    "trade": "Чем живут",
    "interest": "Чего добиваются",
    "conflict": "С кем не сходятся",
}


@dataclass
class FactionRuntime:
    """Истина по одной фракции плюс то, что герой успел о ней узнать."""

    definition_id: str
    standing: int = 0
    known: bool = False
    facts: list[str] = field(default_factory=list)
    memories: list[dict] = field(default_factory=list)
    # Применённые причины: защита от двойного начисления одного события.
    causes: list[str] = field(default_factory=list)

    @property
    def definition(self) -> FactionDefinition:
        return _BY_ID[self.definition_id]

    def learn_fact(self, fact_id: str) -> bool:
        if fact_id not in FACT_TITLES or fact_id in self.facts:
            return False
        self.facts.append(fact_id)
        return True

    def applied(self, cause_id: str) -> bool:
        return cause_id in self.causes

    def remember(self, cause_id: str, day: float, text: str, delta: int) -> None:
        """Отношение двигается только вместе с записанной причиной.

        Одна причина применяется один раз: повторный вызов с тем же
        `cause_id` не начисляет ничего, даже если его пришлют дважды.
        """
        if cause_id in self.causes:
            return
        self.causes.append(cause_id)
        self.causes = self.causes[-40:]
        before = self.standing
        self.standing = max(STANDING_MIN, min(STANDING_MAX, self.standing + int(delta)))
        self.memories.append({
            "cause": cause_id,
            "day": int(day),
            "text": text,
            "delta": self.standing - before,
        })
        self.memories = self.memories[-6:]

    def stance(self) -> str:
        if self.standing <= HOSTILE:
            return "отказываются давать тебе свои лучшие дела"
        if self.standing >= TRUSTED:
            return "доверяют тебе работу на условиях своих участников"
        if self.standing < 0:
            return "относятся настороженно"
        if self.standing > 0:
            return "относятся благожелательно"
        return "не имеют сложившегося отношения"

    def known_view(self) -> dict:
        """То, что герой действительно может рассказать про эту группу."""
        definition = self.definition
        rows = []
        for fact_id in self.facts:
            if fact_id == "sign":
                rows.append({"id": fact_id, "title": FACT_TITLES[fact_id],
                             "text": definition.public_sign})
            elif fact_id == "trade":
                rows.append({"id": fact_id, "title": FACT_TITLES[fact_id],
                             "text": definition.summary})
            elif fact_id == "interest":
                rows.append({"id": fact_id, "title": FACT_TITLES[fact_id],
                             "text": definition.interest})
            elif fact_id == "conflict":
                rows.append({"id": fact_id, "title": FACT_TITLES[fact_id],
                             "text": definition.conflict})
        return {
            "id": definition.definition_id,
            "name": definition.name,
            "stance": self.stance(),
            "standing": self.standing,
            "facts": rows,
            "lastCause": self.memories[-1]["text"] if self.memories else "",
        }

    def snapshot(self) -> dict:
        return {
            "id": self.definition_id,
            "standing": self.standing,
            "known": self.known,
            "facts": list(self.facts),
            "memories": [dict(row) for row in self.memories],
            "causes": list(self.causes),
        }


class FactionLedger:
    def __init__(self) -> None:
        self._rows = {row.definition_id: FactionRuntime(row.definition_id)
                      for row in FACTIONS}

    def get(self, faction_id: str) -> FactionRuntime | None:
        return self._rows.get(faction_id)

    def all(self) -> list[FactionRuntime]:
        return [self._rows[row.definition_id] for row in FACTIONS]

    def known_views(self) -> list[dict]:
        return [row.known_view() for row in self.all() if row.known]

    def snapshot(self) -> dict:
        return {key: row.snapshot() for key, row in sorted(self._rows.items())}


def faction(faction_id: str) -> FactionDefinition | None:
    return _BY_ID.get(faction_id)


def factions_for_place(place_id: str) -> list[FactionDefinition]:
    """Все группы, которые работают в этом месте, включая общие адреса."""
    return [row for row in FACTIONS
            if place_id in row.place_ids or place_id in row.shared_place_ids]


def faction_for_place(place_id: str) -> FactionDefinition | None:
    """Хозяин места. У общего адреса хозяина нет."""
    return next((row for row in FACTIONS if place_id in row.place_ids), None)


def faction_for_activity(activity_id: str) -> FactionDefinition | None:
    """Чьё это дело.

    Два источника и ни одного вывода по догадке: поимённый список группы и
    её собственное место. Общий адрес владельца не назначает — в городе есть
    дела артели, дела товарищества и дела, которые не принадлежат никому.
    Мастерство тоже не назначает: `city_contacts` растёт у всех, кто работает
    в городе, и не делает человека артельным.
    """
    definition = next((row for row in content.ACTIVITIES
                       if row.definition_id == activity_id), None)
    if definition is None:
        return None
    named = next((row for row in FACTIONS
                  if activity_id in row.owned_activities
                  or activity_id in row.gated_activities), None)
    if named is not None:
        return named
    if definition.place_id:
        return faction_for_place(definition.place_id)
    return None


def owned_activity_ids(definition: FactionDefinition) -> list[str]:
    """Полный список дел группы: поимённые плюс дела её собственных мест."""
    rows = set(definition.owned_activities) | set(definition.gated_activities)
    for activity in content.ACTIVITIES:
        if activity.place_id in definition.place_ids:
            rows.add(activity.definition_id)
    return sorted(rows)


def estranged_actor(faction_id: str) -> str:
    return FACTION_ESTRANGED.get(faction_id, "")


def faction_for_actor(actor_id: str) -> FactionDefinition | None:
    return _BY_ID.get(ACTOR_FACTIONS.get(actor_id, ""))


def cause_id(kind: str, faction_id: str, key: str) -> str:
    """Стабильная причина: что произошло, с кем и по какому поводу."""
    return f"faction:{kind}:{faction_id}:{key}"
