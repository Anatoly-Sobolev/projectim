# Модуль В · Участие в проектах и защита

Схема базы данных PostgreSQL включает 10 таблиц и представление `current_statement` для формирования ведомости по учебной группе.

## Ключи и связи

PK обозначает первичный ключ, FK — внешний. Несколько полей с PK в одной таблице образуют один составной ключ. Сочетание вуза, кафедры и кода группы уникально.

```mermaid
erDiagram
    study_groups ||--o{ students : "включает"
    students ||--o{ participations : "участвует"
    projects ||--o{ participations : "объединяет"
    projects ||--o{ defense_versions : "имеет даты"
    participations ||--o{ responses : "даёт ответ"
    defense_versions ||--o{ responses : "собирает ответы"
    defense_versions ||--o| defense_results : "итог защиты"
    defense_results ||--o{ expert_grades : "получает оценки"
    experts ||--o{ expert_grades : "выставляет"
    defense_results ||--o{ student_results : "личные итоги"
    participations ||--o{ student_results : "получает оценку"

    study_groups {
        INTEGER group_id PK
        TEXT university
        TEXT department
        TEXT code
    }
    students {
        INTEGER student_id PK
        TEXT full_name
        INTEGER group_id FK
    }
    projects {
        INTEGER project_id PK
        TEXT title
        TEXT customer
    }
    participations {
        INTEGER project_id PK,FK
        INTEGER student_id PK,FK
        TEXT role
    }
    defense_versions {
        INTEGER project_id PK,FK
        INTEGER version PK
        TIMESTAMPTZ scheduled_at
        TIMESTAMPTZ created_at
        TEXT reason
    }
    responses {
        INTEGER project_id PK,FK
        INTEGER version PK,FK
        INTEGER student_id PK,FK
        TEXT decision
        TIMESTAMPTZ answered_at
    }
    defense_results {
        INTEGER project_id PK,FK
        INTEGER version PK,FK
        BOOLEAN grading_required
        TEXT acceptance
    }
    experts {
        INTEGER expert_id PK
        TEXT full_name
        TEXT organization
        TEXT position
    }
    expert_grades {
        INTEGER project_id PK,FK
        INTEGER version PK,FK
        INTEGER expert_id PK,FK
        INTEGER grade
        TEXT feedback
        TIMESTAMPTZ graded_at
        BOOLEAN grading_required FK
    }
    student_results {
        INTEGER project_id PK,FK
        INTEGER version PK,FK
        INTEGER student_id PK,FK
        TEXT contribution
        INTEGER final_grade
    }
```

## Как устроена ведомость

- **Состав команды.** Каждый студент состоит в одной учебной группе (`students.group_id`) и может участвовать в нескольких проектах. В одной команде могут быть студенты из разных групп. После перевода ведомость показывает текущую группу студента для всех проектов, включая завершённые.
- **Перенос защиты.** У проекта одна защита с историей дат. Для переноса добавляют строку с большим номером версии, даже если защиту перенесли на более ранний день. Для дат используется `TIMESTAMPTZ`. При вводе указывайте смещение часового пояса. Изменение и удаление версий запрещены.
- **Ответ.** На одну версию участник даёт один ответ — `confirmed` или `declined`. Отсутствие ответа отображается как `pending`. Если `version` равна NULL, дату ещё не назначили. Общий `project_id` в двух внешних ключах исключает ответ за чужой проект.
- **Эксперты.** В `experts` хранятся ФИО, организация и должность. Для каждой версии защиты сначала создают запись в `defense_results`. Затем каждый эксперт может выставить одну оценку команде и оставить отзыв в `expert_grades`. Время выставления заполняется автоматически.
- **Средний балл.** Ведомость вычисляет `expert_grade` как среднее всех полученных оценок текущей версии с округлением до двух знаков. До первой оценки статус равен `pending`, после первой — `graded`. Состав комиссии заранее не задаётся.
- **Защита без оценивания.** При `defense_results.grading_required = FALSE` ведомость показывает `not_required`. В `expert_grades` поле `grading_required` автоматически равно `TRUE`, поэтому составной внешний ключ исключает запись оценки для такой защиты.
- **Итоги.** Решение заказчика относится ко всей команде. Для проекта без заказчика указывают `acceptance = 'not_required'`. Преподаватель фиксирует вклад и итоговую оценку каждого студента отдельно от среднего балла комиссии.

Представление `current_statement` показывает по одной строке на участие с последней версией даты. Ответы и результаты прежних версий остаются в исходных таблицах.

Для ведомости одной группы выбирают строки по `group_id` и сортируют их по ФИО студента и названию проекта.
