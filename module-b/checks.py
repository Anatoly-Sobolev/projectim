"""Обезличенные количества из реестра от 14.12.2026 и проверка правил маршрутизации.

Строки псевдоучастий создаются из итогов по проекту и группе. Они нужны
только для проверки множеств. Это не студенты, оценки или отчёт о работе сервиса.
"""
from collections import Counter

# Столбцы соответствуют четырём группам, представленным на уровнях 1 и 2.
MATRIX = (
    (4, 1, 2, 0), (5, 0, 1, 0), (4, 1, 0, 0), (0, 2, 1, 1),
    (3, 0, 0, 0), (2, 1, 0, 0), (2, 0, 1, 0), (2, 0, 1, 0),
    (2, 0, 0, 0), (2, 0, 0, 0), (1, 0, 0, 0),
)


def aggregates(matrix=MATRIX):
    groups = tuple(map(sum, zip(*matrix)))
    per_project = [sum(n > 0 for n in row) for row in matrix]
    mixed = [row for row, k in zip(matrix, per_project) if k > 1]
    return (len(matrix), sum(groups), groups, sum(per_project),
            len(mixed), sum(map(sum, mixed)))


def check_routes():
    assert aggregates() == (11, 39, (27, 5, 6, 1), 20, 7, 31)
    # Идентификатор условной записи состоит из проекта, группы и порядкового номера.
    rows = [(p, g, i) for p, row in enumerate(MATRIX)
            for g, n in enumerate(row) for i in range(n)]
    expected = frozenset(rows)
    assert len(expected) == len(rows)
    # Уникальный ключ защищает от повторного добавления той же версии строки.
    registry = {}
    for batch in (rows, list(reversed(rows))):
        for record in batch:
            registry[record] = record[1]
        assert set(registry) == expected
    # Меняем версию даты только у П01. Значения 1 и 2 обозначают версии.
    versions = {p: 1 for p in range(len(MATRIX))}
    before = {item: versions[item[0]] for item in registry}
    versions[0] += 1
    affected = {item for item in registry if versions[item[0]] != before[item]}
    assert len(affected) == 7 and all(r[0] == 0 for r in affected)
    assert len(expected - affected) == 32
    # Условные адресаты — участия в команде. Сколько будет уникальных
    # контактов в рабочей системе, из этих агрегатов установить нельзя.
    by_group = Counter(registry[r] for r in affected)
    assert by_group == {0: 4, 1: 1, 2: 2}
    pages = [{r for r, group in registry.items() if group == g} for g in range(4)]
    assert [len(page) for page in pages] == [27, 5, 6, 1]
    assert set.union(*pages) == expected and sum(map(len, pages)) == 39
    affected_by_group = [len(page & affected) for page in pages]
    assert affected_by_group == [4, 1, 2, 0]
    group_filter = set.union(*(page for page in pages if page & affected))
    assert len(group_filter) == 38
    assert len(group_filter - affected) == 31
    assert not affected - group_filter
    # Повторяем проверку для всех проектов и всех групп.
    for p, counts in enumerate(MATRIX):
        members = {item for item in registry if item[0] == p}
        assert len(members) == sum(counts)
        assert tuple(len(members & page) for page in pages) == counts
    return len(registry), len(affected), len(expected - affected), affected_by_group


def selection_audit():
    """Сравнение двух правил на каждом проекте при неизменном составе."""
    _, _, groups, *_ = aggregates()
    # Непересекающиеся множества строк. Один человек мог участвовать неоднократно.
    entries = {(p, g, n) for p, row in enumerate(MATRIX)
               for g, size in enumerate(row) for n in range(size)}
    result = []
    for project, row in enumerate(MATRIX):
        direct = {e for e in entries if e[0] == project}
        affected_groups = {e[1] for e in direct}
        broad = {e for e in entries if e[1] in affected_groups}
        assert direct <= broad
        assert len(broad) == sum(groups[g] for g in affected_groups)
        assert len(direct) == sum(row)
        result.append((len(direct), len(broad), len(broad - direct)))
    assert result[0] == (7, 38, 31) and result[3] == (4, 12, 8)
    assert len(result) == 11 and sum(v[0] for v in result) == 39
    assert (min(k for _, _, k in result), max(k for _, _, k in result)) == (8, 31)
    return tuple(result)


def release_rule(*, same_department, academic, required_scores,
                 has_client, acceptance_required, decision=None):
    """Фрагмент проектируемого правила для одной строки, не расчёт оценки."""
    if not same_department:
        return "нет доступа"
    if not academic or not required_scores or None in required_scores:
        return "уточнить учебные данные"
    if has_client and acceptance_required and decision != "принято":
        return "ожидается приёмка"
    return "можно включить"


def check_decisions():
    """Синтетические граничные условия. Не используются имена и реальные баллы."""
    common = dict(same_department=True, academic=True, required_scores=(1,),
                  has_client=True, acceptance_required=True)
    cases = (
        (dict(same_department=False, decision="принято"), "нет доступа"),
        (dict(academic=False, decision="принято"), "уточнить учебные данные"),
        (dict(required_scores=(None,), decision="принято"), "уточнить учебные данные"),
        (dict(has_client=False, acceptance_required=False), "можно включить"),
        (dict(acceptance_required=False), "можно включить"),
        ({}, "ожидается приёмка"),
        (dict(decision="доработать"), "ожидается приёмка"),
        (dict(decision="принято"), "можно включить"),
    )
    for change, expected in cases:
        assert release_rule(**(common | change)) == expected
    # Ключ ответа состоит из события, его версии и участия. Дата практики
    # хранится независимо. Использованы условные коды версий, а не даты.
    replies = {("защита", 1, "участие"): True}
    assert replies.get(("защита", 1, "участие"))
    assert not replies.get(("защита", 2, "участие"), False)
    return len(cases)


if __name__ == "__main__":
    print("Проекты, записи, итоги по группам, связи, смешанные проекты и их записи")
    print(aggregates())
    print("Повторная загрузка, затронуто, без изменений, распределение П01")
    print(check_routes())
    print("По проекту, по группам целиком, разность")
    print(selection_audit())
    print("Проверены версии ответов. Сценариев выпуска строки", check_decisions())
