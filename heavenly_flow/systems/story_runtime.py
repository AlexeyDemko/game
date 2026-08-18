"""M7 authored/systemic story state machines and Fate significance filtering."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from core.ids import new_instance_id


@dataclass(frozen=True)
class StoryChoiceDefinition:
    choice_id: str
    label: str
    label_ru: str
    description: str
    description_ru: str
    effect: str


@dataclass(frozen=True)
class StoryBeatDefinition:
    beat_id: str
    title: str
    title_ru: str
    text: str
    text_ru: str
    choices: tuple[StoryChoiceDefinition, ...]
    delay_hours: int = 24
    actor_cores: tuple[str, ...] = ()
    place_kind: str = ""


@dataclass(frozen=True)
class StoryDefinition:
    story_id: str
    name: str
    name_ru: str
    scope: str
    start_tick: int
    beats: tuple[StoryBeatDefinition, ...]


def _choice(cid, en, ru, detail, detail_ru, effect):
    return StoryChoiceDefinition(cid, en, ru, detail, detail_ru, effect)


def _beat(bid, en, ru, text, text_ru, choices, delay=24, actors=(), place=""):
    return StoryBeatDefinition(bid, en, ru, text, text_ru, tuple(choices), delay, tuple(actors), place)


STORIES = {row.story_id: row for row in (
    StoryDefinition("story.borrowed_breath", "Borrowed Breath", "Заимствованное дыхание", "personal", 4, (
        _beat("borrowed.symptoms", "A Breath That Is Not Yours", "Дыхание, которое тебе не принадлежит", "After cultivation, your soul answers a heartbeat too late. Mei An recognizes neither an ordinary wound nor a stable reincarnation.", "После совершенствования душа отвечает на один удар сердца позже тела. Мэй Ань видит здесь не обычную рану и не устойчивое перерождение.", (
            _choice("tell_mei", "Tell Mei the whole memory", "Рассказать Мэй всё", "Trust her with the flash of the old breach.", "Доверить ей вспышку памяти о старом разрыве.", "borrowed.tell_full"),
            _choice("partial_truth", "Reveal only the symptom", "Рассказать только о симптоме", "Accept help without yielding the previous life.", "Принять помощь, не отдавая память прошлой жизни.", "borrowed.tell_partial"),
            _choice("conceal", "Conceal it", "Скрыть всё", "Preserve autonomy, but make diagnosis slower and less reliable.", "Сохранить свободу, замедлив и ослабив диагноз.", "borrowed.conceal"),
        ), 18, ("npc.mei_an",)),
        _beat("borrowed.diagnosis", "Counted Days", "Отсчитанные дни", "The pulse pattern repeats. Enough evidence exists for an honest prognosis: roughly one hundred and twenty days, and no true cure known in Reedfall.", "Рисунок пульса повторяется. Данных достаточно для честного прогноза: около ста двадцати дней, а настоящего исцеления в Тростниковом краю не знают.", (
            _choice("accept_prognosis", "Ask for exact signs", "Спросить о точных признаках", "Learn the warning bands and extension limits.", "Узнать пороги предупреждения и пределы продления.", "borrowed.accept"),
            _choice("second_opinion", "Seek another opinion", "Искать второе мнение", "Keep uncertainty and open the archive/hermit route.", "Сохранить неопределённость и открыть путь к архиву или отшельнику.", "borrowed.second_opinion"),
            _choice("deny_prognosis", "Reject the conclusion", "Отвергнуть вывод", "No false cure appears; helpers know less.", "Ложного исцеления не появится; помощники будут знать меньше.", "borrowed.deny"),
        ), 30, ("npc.mei_an",)),
        _beat("borrowed.origin", "Ash Beneath the Reed", "Пепел под тростником", "A slate, a city record and Dawnspine resonance point to the same date: the first Reed Breach, nine years ago.", "Каменная табличка, городская запись и отклик Рассветного хребта указывают на одну дату: первый Тростниковый разрыв девять лет назад.", (
            _choice("archive", "Verify the city record", "Проверить городской архив", "Gain public evidence, leaving an official trace.", "Получить публичное свидетельство, оставив официальный след.", "borrowed.archive"),
            _choice("dawnspine", "Test Dawnspine resonance", "Испытать отклик хребта", "Gain stronger spiritual proof at personal risk.", "Получить более сильное духовное доказательство с личным риском.", "borrowed.dawnspine"),
            _choice("leave_origin", "Leave the origin buried", "Оставить прошлое погребённым", "Protect the secret and lose preparation quality.", "Защитить тайну и ухудшить подготовку.", "borrowed.leave"),
        ), 48, ("npc.luo_sen", "npc.cao_lian")),
        _beat("borrowed.extension", "Forty Borrowed Mornings", "Сорок заимствованных рассветов", "Four extension paths have real costs. None is a permanent cure.", "Четыре пути продления требуют настоящей платы. Ни один не является полным исцелением.", (
            _choice("dew_extension", "Use the promised Moon Dew", "Использовать обещанную Лунную росу", "Consume an existing reserved dose and displace another claim.", "Потратить существующую зарезервированную дозу и вытеснить чужую нужду.", "borrowed.extend_dew"),
            _choice("dusk_extension", "Attempt the dusk transition", "Пройти сумеречный переход", "Gain time through Luo's dangerous compatibility test.", "Получить время через опасное испытание совместимости Ло Сэня.", "borrowed.extend_dusk"),
            _choice("refuse_extension", "Refuse extension", "Отказаться от продления", "Keep every resource free and accept the original span.", "Не отнимать ничьих ресурсов и принять исходный срок.", "borrowed.refuse_extension"),
        ), 72, ("npc.mei_an", "npc.luo_sen")),
        _beat("borrowed.legacy", "A Name for What Remains", "Имя тому, что останется", "Knowledge can be entrusted to a person, bound to a sect record, left as a private clue—or vanish with this body.", "Знание можно доверить человеку, закрепить в записи секты, оставить личной загадкой — или унести вместе с телом.", (
            _choice("legacy_mei", "Entrust Mei", "Доверить Мэй", "She becomes a real holder and may continue the research.", "Она станет настоящей хранительницей и сможет продолжить исследование.", "borrowed.legacy_mei"),
            _choice("legacy_sect", "Seal a sect record", "Запечатать запись в секте", "More durable, but controlled by rank and politics.", "Надёжнее, но доступ зависит от ранга и политики.", "borrowed.legacy_sect"),
            _choice("legacy_none", "Leave no custodian", "Не оставлять хранителя", "Autonomy now; poor discoverability next life.", "Свобода сейчас; слабый путь к наследию в следующей жизни.", "borrowed.legacy_none"),
        ), 72, ("npc.mei_an", "npc.shen_ru")),
        _beat("borrowed.echo", "The Work Continues", "Работа продолжается", "The chosen holder acts on what they truly received. A summary is written; the rest remains a future-life consequence.", "Выбранный хранитель действует лишь на основании реально полученного. Итог записан; остальное станет последствием будущей жизни.", (
            _choice("acknowledge", "Acknowledge the plan", "Принять план", "Close this chapter without pretending the condition is cured.", "Закрыть главу, не притворяясь, будто недуг исцелён.", "borrowed.complete"),
        ), 0, ("npc.mei_an",)),
    )),
    StoryDefinition("story.promised_dose", "The Promised Dose", "Обещанная доза", "relationship", 72, (
        _beat("dose.shortage", "One Dose, Three Names", "Одна доза — три имени", "The Moon Dew ledger names fever patients, a sect applicant and Mei's old promise. The stock contains only real lots.", "В книге Лунной росы записаны больные лихорадкой, претендент в секту и старое обещание Мэй. В запасе — лишь реальные партии.", (
            _choice("inspect_ledger", "Inspect ownership", "Проверить владельцев", "Learn which promises actually reserve stock.", "Узнать, какие обещания действительно удерживают запас.", "dose.inspect"),
            _choice("ignore_shortage", "Refuse involvement", "Не вмешиваться", "Mei chooses by her priorities; the outcome still occurs.", "Мэй решит по своим приоритетам; последствие всё равно наступит.", "dose.ignore"),
        ), 24, ("npc.mei_an", "npc.qiao_fen")),
        _beat("dose.claims", "A Dose Already Promised", "Доза уже обещана", "Reassigning the dose is possible, but kindness to one person is a material loss to another.", "Дозу можно переназначить, но милосердие к одному станет материальной потерей другого.", (
            _choice("dose_patients", "Honor the clinic reserve", "Отдать больным", "Patients receive the existing healer reservation.", "Больные получат существующий резерв лечебницы.", "dose.patients"),
            _choice("dose_applicant", "Give it to the applicant", "Отдать претенденту", "Admission support rises; clinic need remains unmet.", "Поддержка при вступлении растёт; нужда лечебницы остаётся.", "dose.applicant"),
            _choice("dose_self", "Claim it for extension", "Забрать для продления", "Borrowed Breath may gain time; both claims remember the cost.", "Заимствованное дыхание может получить время; обе стороны запомнят цену.", "dose.self"),
        ), 36, ("npc.mei_an", "npc.qiao_fen")),
        _beat("dose.truth", "Whose Mercy Was It?", "Чьё это было милосердие?", "The transfer history can be published, negotiated privately or concealed. Ownership truth changes testimony.", "Историю передачи можно обнародовать, обсудить тайно или скрыть. Правда о владельцах изменит свидетельства.", (
            _choice("publish_transfer", "Publish the ledger", "Обнародовать книгу", "Public knowledge rises; the responsible actor cannot own the story alone.", "Растёт публичное знание; виновник больше не владеет историей единолично.", "dose.publish"),
            _choice("private_transfer", "Settle it privately", "Решить без огласки", "Trust may rise, but public evidence does not.", "Доверие может вырасти, но публичных доказательств не станет.", "dose.private"),
            _choice("conceal_transfer", "Conceal the transfer", "Скрыть передачу", "Creates evidence for a later discipline case.", "Создаёт улику для будущего дисциплинарного дела.", "dose.conceal"),
        ), 72, ("npc.mei_an", "npc.cao_lian")),
        _beat("dose.aftermath", "The Empty Shelf", "Пустая полка", "The person who did not receive the dose changes plans, obligations and testimony rather than forgetting.", "Тот, кто не получил дозу, меняет планы, долги и показания, а не забывает случившееся.", (
            _choice("accept_cost", "Accept the cost", "Признать цену", "Record the displaced claim as a persistent consequence.", "Записать вытесненную нужду как постоянное последствие.", "dose.aftermath"),
        ), 120, ("npc.mei_an", "npc.qiao_fen")),
        _beat("dose.payoff", "What the Dose Bought", "Что купила доза", "During rising pressure, the saved claimant supplies aid, testimony or resentment according to the actual transfer.", "При растущем давлении спасённая сторона приносит помощь, свидетельство или обиду — согласно настоящей передаче.", (
            _choice("witness_payoff", "Let the consequence stand", "Принять последствие", "Close the chain with no universal reward.", "Завершить цепочку без универсальной награды.", "dose.complete"),
        ), 0, ("npc.mei_an", "npc.qiao_fen")),
    )),
    StoryDefinition("story.green_water_iron_root", "Green Water, Iron Root", "Зелёная вода, железный корень", "sect", 24, (
        _beat("sect.gate", "Before the Reed Gate", "Перед Тростниковыми вратами", "Verdant Reed offers protection, monopoly and obligations. Entry begins with a petition, not a realm check.", "Зелёный Тростник предлагает защиту, монополию и обязанности. Вступление начинается с прошения, а не проверки realm.", (
            _choice("petition", "Petition for the Trial", "Просить испытание", "Begin the Three Proofs without guaranteed admission.", "Начать Три доказательства без гарантии вступления.", "sect.petition"),
            _choice("observe_gate", "Remain an observing outsider", "Остаться наблюдателем", "Learn public doctrine without accepting liability.", "Узнать публичное учение, не принимая обязательств.", "sect.observe"),
            _choice("reject_sect", "Reject the institution", "Отвергнуть секту", "The arc continues from outside; access stays costly.", "Арка продолжится снаружи; доступ останется дорогим.", "sect.reject"),
        ), 24, ("npc.shen_ru", "npc.qiao_fen"), "sect"),
        _beat("sect.proof", "A Witness Is Not a Trophy", "Свидетель — не трофей", "One costly act can become a Root, Bend or Clear Water proof only if a living witness submits what they know.", "Поступок станет доказательством Корня, Изгиба или Чистой воды лишь тогда, когда живой свидетель передаст известное ему.", (
            _choice("proof_root", "Submit a costly commitment", "Представить исполненное обязательство", "Record Root through sustained cost.", "Записать Корень через длительную цену.", "sect.proof_root"),
            _choice("proof_bend", "Submit a restrained resolution", "Представить гибкое решение", "Record Bend without overpowering the conflict.", "Записать Изгиб без силового подавления конфликта.", "sect.proof_bend"),
            _choice("proof_clear", "Submit stable restraint", "Представить устойчивое воздержание", "Record Clear Water under temptation.", "Записать Чистую воду перед искушением.", "sect.proof_clear"),
        ), 36, ("npc.shen_ru",)),
        _beat("sect.garden", "The Garden Draw", "Расход сада", "Wei Nuo's copied figures disagree with the official Moonwell report. The discrepancy explains both medicine and dying water.", "Копии Вэй Но расходятся с официальным отчётом Лунного колодца. Несоответствие объясняет и лекарства, и умирающую воду.", (
            _choice("protect_wei", "Protect Wei's confidence", "Сохранить доверие Вэй", "Reform keeps evidence but public knowledge waits.", "Реформаторы сохранят доказательство, но общество пока не узнает.", "sect.evidence_reform"),
            _choice("report_shen", "Report it to Shen", "Доложить Шэню", "Orthodoxy gains the evidence and controls its timing.", "Ортодоксы получают улику и контролируют момент огласки.", "sect.evidence_orthodox"),
            _choice("publish_garden", "Publish both ledgers", "Обнародовать обе книги", "Public pressure rises; Wei bears immediate risk.", "Общественное давление растёт; Вэй немедленно рискует.", "sect.evidence_public"),
        ), 48, ("npc.wei_nuo", "npc.shen_ru")),
        _beat("sect.seal", "The Forged Entry Seal", "Поддельная печать", "A forged seal has traceable ink, motive and a living applicant. It is evidence, not a reputation subtraction.", "У поддельной печати есть отслеживаемая тушь, мотив и живой претендент. Это улика, а не вычитание репутации.", (
            _choice("expose_seal", "Expose it with evidence", "Разоблачить с уликами", "Open a discipline case with due process.", "Открыть дисциплинарное дело с разбирательством.", "sect.seal_expose"),
            _choice("return_seal", "Return it privately", "Вернуть тайно", "Create an obligation and preserve uncertainty.", "Создать долг и сохранить неопределённость.", "sect.seal_return"),
            _choice("use_seal", "Use the forged access", "Использовать подделку", "Gain temporary access and a discoverable crime.", "Получить временный доступ и раскрываемое преступление.", "sect.seal_use"),
        ), 48, ("npc.qiao_fen", "npc.shen_ru")),
        _beat("sect.hearing", "Trial of Three Proofs", "Испытание Трёх доказательств", "The hearing weighs witnessed proof, sponsor, doctrine fit and known cases. Talent is not admission currency.", "На слушании взвесят свидетельства, поручителя, соответствие учению и известные дела. Талант не служит валютой вступления.", (
            _choice("request_hearing", "Request a hearing", "Просить слушание", "Evaluate actual proof state; failure becomes guest/rejection, not death.", "Оценить реальные доказательства; неудача ведёт к гостевому статусу или отказу, а не смерти.", "sect.hearing"),
            _choice("remain_outside", "Remain outside", "Остаться снаружи", "Preserve independence through the internal conflict.", "Сохранить независимость во время внутреннего конфликта.", "sect.outside"),
        ), 72, ("npc.shen_ru",)),
        _beat("sect.council", "Council at the Gate", "Совет у врат", "Array protection, public medicine and institutional survival cannot all be maximized. Evidence has owners and absences.", "Защиту формации, общедоступные лекарства и выживание учреждения нельзя одновременно довести до предела. У свидетельств есть владельцы и пробелы.", (
            _choice("council_reform", "Support Living Reed Reform", "Поддержать Живой Тростник", "Reduce extraction and open clinic stock.", "Сократить изъятие и открыть запасы лечебницы.", "sect.council_reform"),
            _choice("council_orthodox", "Support Continuity", "Поддержать преемственность", "Fortify the array and keep authority concentrated.", "Укрепить формацию и сохранить власть сосредоточенной.", "sect.council_orthodox"),
            _choice("council_split", "Refuse the false unity", "Отказаться от ложного единства", "The institution divides, preserving competing knowledge centers.", "Учреждение раскалывается, сохраняя два центра знания.", "sect.council_split"),
        ), 96, ("npc.shen_ru", "npc.wei_nuo")),
        _beat("sect.aftermath", "The Reed Takes a New Shape", "Тростник принимает новую форму", "Access, extraction, loyalties and future duties now follow the council outcome—even if the player never joined.", "Доступ, изъятие, верность и будущие обязанности теперь следуют решению совета — даже если игрок не вступал.", (
            _choice("sect_acknowledge", "Accept the transformed institution", "Принять изменившуюся секту", "Close the arc while preserving membership consequences.", "Завершить арку, сохранив последствия членства.", "sect.complete"),
        ), 0, ("npc.shen_ru", "npc.wei_nuo")),
    )),
    StoryDefinition("story.reed_breach", "The Reed Breach", "Тростниковый разрыв", "regional", 120, (
        _beat("breach.signs", "Water, Ore, Beasts", "Вода, руда, звери", "Dry buckets, warm iron and displaced animals are three symptoms in different systems—not random omens.", "Сухие колодцы, тёплое железо и бегущие звери — три симптома в разных системах, а не случайные знамения.", (
            _choice("trace_water", "Trace the missing water", "Проследить исчезающую воду", "Verify one elemental pressure through place state.", "Проверить одно давление стихии через состояние места.", "breach.sign_water"),
            _choice("trace_mine", "Inspect the warm ore", "Осмотреть тёплую руду", "Verify the quarry pressure through work and stock.", "Проверить давление каменоломни через труд и запасы.", "breach.sign_mine"),
            _choice("trace_beasts", "Follow the displaced beasts", "Проследить за зверями", "Verify ecology movement rather than spawning a convenient enemy.", "Проверить движение экологии, не создавая удобного врага.", "breach.sign_beasts"),
        ), 48, ("npc.lin_shuo", "npc.wei_nuo")),
        _beat("breach.claims", "Three Honest Accusations", "Три честных обвинения", "Sect, mine and city each hold a defensible explanation and an inconvenient omission.", "У секты, шахты и города есть оправданное объяснение и неудобное умолчание.", (
            _choice("hear_all", "Record all three claims", "Записать все три версии", "Knowledge remains attributed instead of becoming omniscient truth.", "Знание сохранит источники и не станет всеведущей истиной.", "breach.claims_all"),
            _choice("choose_claim", "Trust one institution", "Довериться одной стороне", "Preparation is faster but biased.", "Подготовка ускорится, но станет пристрастной.", "breach.claims_one"),
        ), 72, ("npc.shen_ru", "npc.lin_shuo", "npc.cao_lian")),
        _beat("breach.proof", "A Costly Link", "Дорогое звено", "A failed brace, missing Dew yield and old array mark form the first verified causal link.", "Сломанная крепь, недобор Росы и старый знак формации образуют первое проверенное причинное звено.", (
            _choice("preserve_proof", "Preserve the linked evidence", "Сохранить связанные улики", "Increase model quality; the evidence remains owned.", "Повысить качество модели; улики сохранят владельцев.", "breach.proof_preserve"),
            _choice("trade_proof", "Trade it for access", "Обменять улику на доступ", "Open a route while one faction controls the fact.", "Открыть путь, передав одной стороне контроль над фактом.", "breach.proof_trade"),
        ), 72, ("npc.wei_nuo", "npc.yan_bo")),
        _beat("breach.observatory", "The Drowned Observatory", "Затопленная обсерватория", "Map evidence, relationship knowledge, sect authority or dangerous exploration can each reveal the regulator.", "К регулятору ведут карта, доверенное знание, власть секты или опасное исследование.", (
            _choice("open_observatory", "Assemble legitimate access", "Собрать законный доступ", "Use known people and evidence.", "Использовать знакомых людей и доказательства.", "breach.observatory_access"),
            _choice("break_observatory", "Enter through the broken line", "Войти через разлом", "Gain access with injury and legal risk.", "Получить доступ ценой ранения и правового риска.", "breach.observatory_break"),
            _choice("miss_observatory", "Leave it to the coalition", "Оставить коалиции", "The story continues with worse information.", "История продолжится с худшими сведениями.", "breach.observatory_missed"),
        ), 96, ("npc.luo_sen", "npc.cao_lian")),
        _beat("breach.proposals", "Three Remedies, No Innocent One", "Три решения без невиновных", "Repair protects the sect, redistribution hurts its garden, and venting saves water by risking the mine.", "Ремонт защищает секту, перераспределение бьёт по саду, а сброс спасает воду ценой риска шахте.", (
            _choice("prepare_repair", "Prepare orthodox repair", "Готовить ортодоксальный ремонт", "Spend array materials and preserve authority.", "Тратить материалы формации и сохранить власть.", "breach.prepare_repair"),
            _choice("prepare_redistribute", "Prepare redistribution", "Готовить перераспределение", "Reduce garden draw and strengthen public water.", "Снизить расход сада и укрепить общую воду.", "breach.prepare_redistribute"),
            _choice("prepare_vent", "Prepare a controlled vent", "Готовить управляемый сброс", "Protect basin flow while accepting quarry danger.", "Защитить течение края, приняв риск каменоломни.", "breach.prepare_vent"),
        ), 15 * 24, ("npc.shen_ru", "npc.wei_nuo", "npc.lin_shuo")),
        _beat("breach.preparation", "Fifteen Days of Weight", "Пятнадцать дней тяжести", "Real actors, lots, duties and knowledge determine readiness. The player may help, oppose or abstain.", "Готовность определяют реальные люди, партии, обязанности и знания. Игрок может помочь, мешать или воздержаться.", (
            _choice("commit_preparation", "Commit your time and standing", "Вложить время и положение", "Improve the chosen proposal at opportunity cost.", "Улучшить выбранное решение ценой других возможностей.", "breach.prepare_commit"),
            _choice("abstain_preparation", "Abstain", "Воздержаться", "The coalition prepares from its own state.", "Коалиция готовится из собственного состояния.", "breach.prepare_abstain"),
        ), 48, ("npc.mei_an", "npc.shen_ru")),
        _beat("breach.climax", "Closing the Reed Breach", "Закрытие Тростникового разрыва", "The chosen preparation now meets the actual pressure model. Failure changes casualties and places; it does not erase the campaign.", "Выбранная подготовка сталкивается с настоящей моделью давления. Неудача меняет потери и места, но не стирает кампанию.", (
            _choice("enact_plan", "Enact the prepared plan", "Исполнить подготовленный план", "Resolve through accumulated state, not a detached final roll.", "Разрешить кризис накопленным состоянием, а не отдельным финальным броском.", "breach.enact"),
            _choice("withdraw_climax", "Withdraw before commitment", "Отойти до решающего шага", "NPCs continue with their own knowledge and readiness.", "NPC продолжат со своими знаниями и готовностью.", "breach.withdraw"),
        ), 72, ("npc.shen_ru", "npc.wei_nuo", "npc.lin_shuo")),
        _beat("breach.aftermath", "A Basin Remembers", "Край помнит", "Water, quarry, sect and public memory retain the result. There is no victory chest.", "Вода, каменоломня, секта и общественная память сохраняют итог. Сундука за победу нет.", (
            _choice("record_aftermath", "Record what changed", "Записать перемены", "Close the regional chapter with persistent state.", "Завершить региональную главу постоянным состоянием.", "breach.complete"),
        ), 0, ("npc.cao_lian", "npc.mei_an")),
    )),
)}


@dataclass
class StoryState:
    story_id: str
    status: str = "dormant"
    beat_index: int = 0
    due_tick: int = 0
    pending_id: str = ""
    pending_deadline: int = 0
    cast: dict[str, Optional[int]] = field(default_factory=dict)
    flags: dict = field(default_factory=dict)
    evidence_ids: list[str] = field(default_factory=list)
    history: list[dict] = field(default_factory=list)
    outcome: str = ""


class StorySystem:
    """Persistent story scheduler; actors may die and decisions may resolve offscreen."""

    SIGNIFICANT_TYPES = {
        "death", "player_death", "npc_death", "combat", "breakthrough", "npc_breakthrough",
        "met_player", "player_intersection", "scripture", "story_beat", "story_consequence",
        "sect_admission", "sect_succession", "sect_discipline", "relationship_turn",
    }

    def __init__(self):
        self.states: dict[str, StoryState] = {}
        self.pending_story_id: str = ""
        self.global_flags: dict = {}
        self.last_tick = -1

    def initialize(self, world, tick: int = 0, player=None) -> None:
        cast = {getattr(npc, "authored_core_id", ""): npc.id for npc in (world.npcs if world else [])}
        self.states = {}
        for definition in STORIES.values():
            cores = {core for beat in definition.beats for core in beat.actor_cores}
            self.states[definition.story_id] = StoryState(
                definition.story_id, "active", 0, int(tick) + definition.start_tick,
                cast={core: cast.get(core) for core in cores},
                flags=(
                    {"diagnosisConfidence": 0.15, "whoKnows": [], "daysRemaining": 120, "extensionComponents": [], "legacyPrepared": False}
                    if definition.story_id == "story.borrowed_breath" else {}
                ),
            )
        self.last_tick = int(tick)
        if player is not None and not any(row.get("definition_id") == "condition.borrowed_breath" for row in player.cultivation.conditions):
            player.cultivation.conditions.append({
                "definition_id": "condition.borrowed_breath", "name": "Borrowed Breath",
                "nameRu": "Заимствованное дыхание", "daysRemaining": 120,
                "description": "The reincarnated soul and mortal body are not fully synchronized; extension is possible, cure is not promised.",
                "severity": "mortal",
            })

    def _at_required_place(self, state: StoryState, beat: StoryBeatDefinition, engine) -> bool:
        required_kind = beat.place_kind
        # Every internal Verdant Reed beat belongs at that institution. Once
        # the player walks away, its members get a grace period and then act
        # without teleporting the player into their council chamber.
        if state.story_id == "story.green_water_iron_root":
            required_kind = "sect"
        if not required_kind:
            return True
        place = engine.current_place
        if not place or place.kind != required_kind:
            return False
        if required_kind == "sect":
            return place.sect_id == engine.sect_system.verdant_id
        return True

    def _eligible(self, state: StoryState, beat: StoryBeatDefinition, engine, tick: int) -> bool:
        if tick < state.due_tick or state.pending_id or state.status != "active":
            return False
        if not self._at_required_place(state, beat, engine):
            return False
        # Do not put four choices on the player at once. A pending combat,
        # cultivation warning, death or story decision always has priority.
        return not (engine._pending_combat or engine._pending_cultivation_session or engine._rebirth_pending)

    def tick(self, tick: int, engine) -> list[dict]:
        previous_tick = self.last_tick
        self.last_tick = int(tick)
        events: list[dict] = []
        borrowed = self.states.get("story.borrowed_breath")
        if borrowed:
            elapsed_days = max(0, int(tick) // 24 - max(0, int(previous_tick)) // 24)
            borrowed.flags["daysRemaining"] = max(
                0, int(borrowed.flags.get("daysRemaining", 120)) - elapsed_days
            )
            condition = next((row for row in engine.player.cultivation.conditions if row.get("definition_id") == "condition.borrowed_breath"), None)
            if condition is None:
                condition = {"definition_id": "condition.borrowed_breath", "name": "Borrowed Breath", "nameRu": "Заимствованное дыхание", "severity": "mortal"}
                engine.player.cultivation.conditions.append(condition)
            condition["daysRemaining"] = borrowed.flags["daysRemaining"]
        if self.pending_story_id:
            state = self.states[self.pending_story_id]
            if (
                not engine.player.is_alive
                or engine._rebirth_pending is not None
                or (state.pending_deadline and tick >= state.pending_deadline)
            ):
                events.extend(self.resolve(state.pending_id, "", engine, offscreen=True)[2])
            return events
        for definition in STORIES.values():
            state = self.states.get(definition.story_id)
            if not state or state.beat_index >= len(definition.beats):
                continue
            beat = definition.beats[state.beat_index]
            wrong_place = not self._at_required_place(state, beat, engine)
            absence_deadline = state.due_tick + max(72, beat.delay_hours * 2)
            if wrong_place and tick >= absence_deadline:
                # The institution does not freeze because the player ignored
                # its gate. Give the player a generous visit window, then let
                # the authored cast choose from its own priorities.
                state.pending_id = f"{beat.beat_id}:{new_instance_id('decision')}"
                state.pending_deadline = int(tick)
                self.pending_story_id = state.story_id
                previous_speed = engine.time_system.speed.value
                engine._acquire_pause_token(f"story:{state.pending_id}", previous_speed)
                events.extend(self.resolve(state.pending_id, "", engine, offscreen=True)[2])
                break
            if self._eligible(state, beat, engine, tick):
                state.pending_id = f"{beat.beat_id}:{new_instance_id('decision')}"
                state.pending_deadline = tick + max(24, beat.delay_hours * 2)
                self.pending_story_id = state.story_id
                previous = engine.time_system.speed.value
                engine._acquire_pause_token(f"story:{state.pending_id}", previous)
                events.append({"type": "story_pending", "storyId": state.story_id, "beatId": beat.beat_id})
                break
        return events

    def pending_projection(self, language: str = "ru") -> dict:
        if not self.pending_story_id:
            return {}
        state, definition = self.states[self.pending_story_id], STORIES[self.pending_story_id]
        beat = definition.beats[state.beat_index]
        ru = language == "ru"
        return {
            "decisionId": state.pending_id, "storyId": state.story_id, "story": definition.name_ru if ru else definition.name,
            "scope": definition.scope, "beatId": beat.beat_id, "title": beat.title_ru if ru else beat.title,
            "text": beat.text_ru if ru else beat.text, "deadlineTick": state.pending_deadline,
            "choices": [{"id": row.choice_id, "label": row.label_ru if ru else row.label, "description": row.description_ru if ru else row.description} for row in beat.choices],
        }

    def resolve(self, decision_id: str, choice_id: str, engine, offscreen: bool = False) -> tuple[bool, str, list[dict]]:
        if not self.pending_story_id:
            return False, "No story decision is pending.", []
        state, definition = self.states[self.pending_story_id], STORIES[self.pending_story_id]
        beat = definition.beats[state.beat_index]
        if decision_id and state.pending_id != decision_id:
            return False, "That decision is no longer active.", []
        choice = next((row for row in beat.choices if row.choice_id == choice_id), None)
        if offscreen:
            choice = self._offscreen_choice(state, beat, engine)
        if not choice:
            return False, "Unknown story choice.", []
        result = self._apply_effect(choice.effect, state, engine, offscreen)
        history = {
            "tick": engine.current_tick, "beatId": beat.beat_id, "title": beat.title,
            "titleRu": beat.title_ru, "choiceId": choice.choice_id, "choice": choice.label,
            "choiceRu": choice.label_ru, "effect": choice.effect, "result": result,
            "offscreen": offscreen, "significance": "turning_point",
        }
        state.history.append(history)
        for core in beat.actor_cores:
            npc_id = state.cast.get(core)
            npc = engine.get_npc_by_id(npc_id) if npc_id is not None else None
            if npc and npc.is_alive:
                engine.add_npc_event(npc.id, "story_beat", f"{beat.title}: {choice.label}. {result}", {"character_id": npc.id, "storyId": state.story_id, "beatId": beat.beat_id, "significance": "turning_point"})
        engine.add_event("story_beat", f"{beat.title}: {choice.label}. {result}", {"storyId": state.story_id, "beatId": beat.beat_id, "choiceId": choice.choice_id, "cause_ids": [beat.beat_id], "consequences": [choice.effect], "significance": "turning_point", "title": beat.title})
        token = f"story:{state.pending_id}"
        state.pending_id, state.pending_deadline = "", 0
        self.pending_story_id = ""
        engine._release_pause_token(token)
        if engine._rebirth_pending is not None or not engine.player.is_alive:
            engine.time_system.pause()
        state.beat_index += 1
        if state.beat_index >= len(definition.beats):
            state.status, state.outcome = "completed", str(result)
        else:
            state.due_tick = engine.current_tick + max(1, beat.delay_hours)
        return True, result, [{"type": "story_resolved", "storyId": state.story_id, "beatId": beat.beat_id}]

    def _offscreen_choice(self, state: StoryState, beat: StoryBeatDefinition, engine) -> StoryChoiceDefinition:
        # Actor priorities, not a random roll. Reformers protect evidence,
        # healers honor patients, and the regional coalition uses prepared state.
        preferred = {
            "dose.claims": "dose_patients", "sect.garden": "protect_wei",
            "sect.council": "council_reform", "breach.climax": "enact_plan",
        }.get(beat.beat_id)
        return next((row for row in beat.choices if row.choice_id == preferred), beat.choices[-1])

    def _actor(self, state: StoryState, core: str, engine):
        actor_id = state.cast.get(core)
        return engine.get_npc_by_id(actor_id) if actor_id is not None else None

    def _remember(self, state: StoryState, evidence_id: str) -> None:
        if evidence_id not in state.evidence_ids:
            state.evidence_ids.append(evidence_id)

    def _apply_effect(self, effect: str, state: StoryState, engine, offscreen: bool) -> str:
        flags = state.flags
        if effect.startswith("borrowed."):
            mei = self._actor(state, "npc.mei_an", engine)
            if effect == "borrowed.tell_full":
                flags["diagnosisConfidence"] = .72; flags["whoKnows"] = [mei.id] if mei else []
                if mei: engine.relationship_manager.get_or_create_relationship(0, mei.id).adjust_axes({"trust": 12, "respect": 4})
                return "Mei received the previous-life clue and can act on it."
            if effect == "borrowed.tell_partial": flags["diagnosisConfidence"] = .48; return "The symptom is known; its origin remains private."
            if effect == "borrowed.conceal": flags["diagnosisConfidence"] = .22; return "Diagnosis remains weak and no helper gains the hidden memory."
            if effect in {"borrowed.accept", "borrowed.second_opinion", "borrowed.deny"}:
                flags["diagnosisConfidence"] = max(flags.get("diagnosisConfidence", 0), .9 if effect == "borrowed.accept" else .62 if effect == "borrowed.second_opinion" else .35)
                return "The 120-day band is recorded honestly; no false cure was created."
            if effect in {"borrowed.archive", "borrowed.dawnspine"}: self._remember(state, f"evidence:{effect}"); return "A sourced link to the first breach was preserved."
            if effect == "borrowed.leave": return "The origin remains hidden; later preparation loses one verified link."
            if effect == "borrowed.extend_dew":
                lots = engine.economy_system.claim_reservation("need.reedfall_healer", "condition.borrowed_breath", engine.current_tick)
                if not lots: return "No reserved Moon Dew remained; the attempted extension failed without fabricating stock."
                flags["daysRemaining"] += 40; flags["extensionComponents"].append("moon_dew")
                return "One real Moon Dew lot was consumed; forty mornings were added and the clinic claim was displaced."
            if effect == "borrowed.extend_dusk": flags["daysRemaining"] += 40; flags["extensionComponents"].append("dusk_transition"); return "The dangerous transition added forty mornings and a turbulence debt."
            if effect == "borrowed.refuse_extension": return "All scarce resources remain available to their prior claims."
            if effect.startswith("borrowed.legacy_"):
                flags["legacyPrepared"], flags["legacyHolder"] = effect != "borrowed.legacy_none", effect.split("_")[-1]
                return "Legacy custody now has a real holder and discovery path." if flags["legacyPrepared"] else "No custodian was created; the next life may never recover this knowledge."
            return "The condition remains finite; its recorded legacy state will survive the body."

        if effect.startswith("dose."):
            mei, qiao = self._actor(state, "npc.mei_an", engine), self._actor(state, "npc.qiao_fen", engine)
            if effect == "dose.inspect": self._remember(state, "evidence:moon_dew_ledger"); return "Both reservations and their owners became known."
            if effect == "dose.ignore": flags["recipient"] = "patients"; return "Mei honored patients by her own priorities; the player did not own the decision."
            reservations = {"dose.patients": ("need.reedfall_healer", "clinic.patients"), "dose.applicant": ("contract.sect_admission", "applicant.qiao_fen"), "dose.self": ("need.reedfall_healer", "condition.borrowed_breath")}
            if effect in reservations:
                reservation, owner = reservations[effect]
                lots = engine.economy_system.claim_reservation(reservation, owner, engine.current_tick)
                flags["recipient"] = effect.split(".")[-1] if lots else "none"
                if effect == "dose.self" and lots:
                    borrowed = self.states["story.borrowed_breath"]; borrowed.flags["daysRemaining"] += 40; borrowed.flags["extensionComponents"].append("moon_dew")
                if mei: engine.relationship_manager.get_or_create_relationship(0, mei.id).adjust_axes({"trust": 8 if effect == "dose.patients" else -6})
                if qiao: engine.relationship_manager.get_or_create_relationship(0, qiao.id).adjust_axes({"respect": 8 if effect == "dose.applicant" else -4})
                return "An existing reserved lot changed owner; the displaced claim remains in state." if lots else "The claimed reservation was already gone; no replacement reward appeared."
            if effect == "dose.publish": self.global_flags["publicDewLedger"] = True; return "The transfer became public evidence."
            if effect == "dose.private": return "A private obligation replaced public evidence."
            if effect == "dose.conceal": self._remember(state, "evidence:concealed_dew_transfer"); return "Concealment created discoverable evidence for discipline."
            return f"The {flags.get('recipient', 'unresolved')} outcome now affects later aid and testimony."

        if effect.startswith("sect."):
            sect = engine.sect_system
            if effect == "sect.petition": return sect.petition(0, engine.current_tick)[1]
            if effect in {"sect.observe", "sect.reject"}: flags["position"] = effect.split(".")[-1]; return "The sect arc continues without membership and without free library access."
            proof = {"sect.proof_root": "root", "sect.proof_bend": "bend", "sect.proof_clear": "clear_water"}.get(effect)
            if proof:
                recorded = sect.record_proof(0, proof, f"evidence:{effect}", effect.replace("sect.proof_", "").title(), engine.current_tick)
                return "Witnessed proof entered the trial record." if recorded else "The act was remembered, but no active petition could claim it as proof."
            if effect.startswith("sect.evidence_"):
                evidence = f"evidence:garden_draw:{effect.split('_')[-1]}"; self._remember(state, evidence)
                target = "reform" if effect.endswith("reform") or effect.endswith("public") else "orthodox"
                sect.verdant.factions[target].evidence_ids.append(evidence)
                return "The garden discrepancy now has an owner, faction and later council use."
            qiao = self._actor(state, "npc.qiao_fen", engine)
            if effect == "sect.seal_expose": sect.open_discipline_case(qiao.id if qiao else -1, "forged proof", ["evidence:forged_seal_ink"], engine.current_tick); return "A traceable discipline case opened; no automatic punishment occurred."
            if effect == "sect.seal_return":
                if qiao: engine.relationship_manager.record_obligation(qiao.id, 0, "The returned forged seal", due_tick=engine.current_tick + 240)
                return "Private mercy became an obligation, not free friendship."
            if effect == "sect.seal_use": sect.open_discipline_case(0, "used forged access", ["evidence:forged_seal_trace"], engine.current_tick); return "Temporary access created a discoverable case against the player."
            if effect == "sect.hearing": return sect.evaluate_admission(0, engine.current_tick)[1]
            if effect == "sect.outside": return "The internal decision continues with the player as an independent witness."
            outcomes = {"sect.council_reform": "reform", "sect.council_orthodox": "orthodox", "sect.council_split": "split"}
            if effect in outcomes: flags["councilOutcome"] = outcomes[effect]; return sect.apply_council_outcome(outcomes[effect], state.evidence_ids, engine.current_tick)[1]
            return "Membership, access and liabilities remain attached to the transformed sect."

        if effect.startswith("breach."):
            if effect.startswith("breach.sign_"): self._remember(state, f"evidence:{effect}"); return "A symptom became a sourced regional fact."
            if effect == "breach.claims_all": flags["modelQuality"] = flags.get("modelQuality", 0) + 3; return "Three attributed beliefs were recorded without declaring one omniscient truth."
            if effect == "breach.claims_one": flags["modelQuality"] = flags.get("modelQuality", 0) + 1; flags["bias"] = True; return "Preparation accelerated with a known institutional bias."
            if effect == "breach.proof_preserve": self._remember(state, "evidence:five_line_link"); flags["modelQuality"] = flags.get("modelQuality", 0) + 2; return "The first causal link remains available to every later resolver."
            if effect == "breach.proof_trade": flags["controlledEvidence"] = True; return "Access improved while one faction now controls the fact."
            if effect == "breach.observatory_access": flags["observatory"] = "opened"; flags["modelQuality"] = flags.get("modelQuality", 0) + 2; return "The regulator opened through people and evidence already earned."
            if effect == "breach.observatory_break": flags["observatory"] = "breached"; engine.player.wounds.append({"definition_id": "wound.array_burn", "name": "Array Burn", "severity": 18, "recovery_hours": 96}); return "The regulator opened with a real wound and legal trace."
            if effect == "breach.observatory_missed": flags["observatory"] = "missed"; return "The coalition will act with worse information; the campaign continues."
            if effect.startswith("breach.prepare_") and effect not in {"breach.prepare_commit", "breach.prepare_abstain"}: flags["proposal"] = effect.split("prepare_")[-1]; return "A proposal with explicit winners, losers and resource needs was selected."
            if effect == "breach.prepare_commit": flags["readiness"] = flags.get("readiness", 0) + 2; return "Player time and standing improved readiness at opportunity cost."
            if effect == "breach.prepare_abstain": return "NPC readiness remains based on their own stocks, actors and evidence."
            if effect in {"breach.enact", "breach.withdraw"}:
                quality = flags.get("modelQuality", 0) + flags.get("readiness", 0)
                flags["outcome"] = "stabilized" if effect == "breach.enact" and quality >= 4 else "scarred"
                if engine.sect_system.verdant.transformation == "unresolved": engine.sect_system.apply_council_outcome("reform" if quality >= 4 else "orthodox", state.evidence_ids, engine.current_tick)
                return f"Reedfall became {flags['outcome']} from accumulated preparation; failure did not erase the world."
            return f"The Basin remembers a {flags.get('outcome', 'scarred')} regional state; no reward chest was created."
        return "The consequence was recorded."

    def on_actor_death(self, actor_id: int, engine) -> None:
        for state in self.states.values():
            for core, cast_id in list(state.cast.items()):
                if cast_id != actor_id:
                    continue
                # No magical recast. A named role becomes absent; definitions
                # use alternate/offscreen choices and imperfect information.
                state.cast[core] = None
                state.flags[f"absent:{core}"] = True

    def filter_fate_events(self, events: list[dict], speed: str = "x1") -> list[dict]:
        """Keep turning points; collapse routine travel/duty spam into time blocks."""
        window = 72 if speed in {"x4", "x8"} else 24
        result: list[dict] = []
        buckets: dict[int, list[dict]] = {}
        for event in events:
            data = event.get("data") or {}
            significant = data.get("significance") in {"turning_point", "state_change"} or event.get("type") in self.SIGNIFICANT_TYPES
            if significant:
                result.append(event)
            else:
                buckets.setdefault(int(event.get("tick", 0)) // window, []).append(event)
        for bucket, rows in buckets.items():
            if not rows:
                continue
            intents = []
            for row in rows:
                value = (row.get("data") or {}).get("intentRu") or (row.get("data") or {}).get("intent") or row.get("type", "routine").replace("_", " ")
                if value not in intents: intents.append(value)
            start = bucket * window
            result.append({
                "id": -start - len(rows), "tick": max(int(row.get("tick", 0)) for row in rows), "type": "routine_summary",
                "message": f"{len(rows)} routine actions across {window} hours: " + ", ".join(intents[:3]) + ("…" if len(intents) > 3 else ""),
                "data": {"count": len(rows), "windowHours": window, "significance": "summary"},
            })
        return sorted(result, key=lambda row: int(row.get("tick", 0)))

    def summary(self, language: str = "ru") -> list[dict]:
        ru = language == "ru"
        result = []
        for definition in STORIES.values():
            state = self.states.get(definition.story_id)
            if state:
                result.append({"id": state.story_id, "name": definition.name_ru if ru else definition.name, "scope": definition.scope, "status": state.status, "current": state.beat_index, "total": len(definition.beats), "outcome": state.outcome})
        return result
