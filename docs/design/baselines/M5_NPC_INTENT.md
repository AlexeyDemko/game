# M5 baseline — NPC intent, knowledge and purposeful travel

Статус: выполнено 15 августа 2026.

## Что стало правдой

- NPC больше не выбирает новую случайную активность каждый час и не телепортируется между регионами. `NpcIntentSystem` хранит need/goal plan, schedule window, utility, известный риск, задачу и физическое путешествие.
- Каждое путешествие имеет `origin`, `destination`, `intent`, `why`, `departTick`, `arrivalTick`, `duration`, `route`, `riskEstimate`, progress и arrival result. Симуляция меняет `current_place_id` только при прибытии; карта читает интерполированную доменную позицию.
- Планировщик выбирает лишь место, о существовании которого NPC знает. Домысел о неизвестном месте не превращается в точный danger score.
- Belief содержит fact/predicate, confidence, source type/source id и learned tick. Свидетельство имеет confidence 1; пересказ теряет уверенность. Месть требует знания конкретного убийцы из witnessed/heard fact: близость или relationship сама по себе не даёт всеведения.
- Relationship хранит отдельные trust/affection/respect/fear/obligation, причинные memories и obligation state machine `Owed → Called → Honored/Broken/Forgiven`. Три проверяемых payoff: information access, teaching access и callable aid/debt.
- LOD: Background планирует агрегированно раз в сутки; Known — раз в 6 часов; Tracked и Fated сохраняют почасовую причинность. Fated не означает скрытую неуязвимость: среди десяти авторских NPC таких только двое.

## Десять значимых NPC

Mei An, Lin Shuo, Qiao Fen, Elder Shen Ru, Wei Nuo, Yan Bo, Magistrate Cao Lian, Su Nian, Luo Sen и Gao Rui получили авторские роли, цели, tolerance к риску, расписания и повторяющуюся личную географию. Их планы связаны с лечебницей и Moon Dew, каменоломней, приёмом в секту, городским законом, торговым маршрутом, кузней, сумеречным исследованием и курьерскими обязанностями.

У каждого есть конкретное главное писание с grade, provenance и realm ceiling. Это первый runtime-контракт исправленной модели: Five Elements/Yin–Yang/Precious Body — семейства, а не три единственных наследия. Реальные acquisition/replacement arcs принадлежат M7–M8.

## UI и локализация

Fates показывает наблюдаемый intent, confidence/source, поездку и ETA, LOD, пять relationship axes и grade/ceiling главного писания. На карте tracked NPC движется по сохранённому маршруту, а не догоняет случайно меняющуюся региональную цель.

Русская литературная проекция покрывает три текущих стартовых писания: название, принцип, главный изъян, 24 узла, все варианты и компромиссы, действия, method state и основные подписи session planner. Английские definition IDs и domain data не меняются при переключении языка.

## Evidence

- `python -m unittest discover -s heavenly_flow/tests -v`: 66 tests pass.
- `python -m tools.m5_report`: 10/10 authored cores, 2 Fated, four scripture grades; 45-day trace contains 192 journeys, 187 already completed, zero invalid contracts and 240 completed tasks.
- 30-year aggregate planner soak: bounded journey/task/belief histories, no missing plans.
- Offscreen Qt/QML smoke: one root object, Russian method projection and physical world entities load without binding errors.

## Осознанные границы

- M5 даёт NPC цель, движение, знание и отношения, но ещё не превращает каждую duty в большую авторскую сцену. Это потребитель M7 story/sect runtime.
- Relationship payoffs уже являются настоящими eligibility contracts; полноценные player commands «попросить сведения / призвать долг / просить обучения» подключаются вместе с диалогами и service UI M7.
- Полное сохранение M5 aggregate state относится к M6. `to_dict` уже содержит необходимые NPC поля, но atomic versioned repository ещё намеренно не создан.
- Полная литературная локализация Chronicle, combat, Fates и всех системных resolver messages остаётся M9; новые M5 данные уже имеют русский draft там, где игрок оценивает технику.

