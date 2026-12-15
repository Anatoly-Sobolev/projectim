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


if __name__ == "__main__":
    print("Проекты, записи, итоги по группам, связи, смешанные проекты и их записи")
    print(aggregates())
    print("Повторная загрузка, затронуто, без изменений, распределение П01")
    print(check_routes())
