# Trailer Production Suite

Модуль автоматизации контроля качества видеоартефактов и учёта этапов согласования при производстве игровых трейлеров.

## Структура проекта

- `src/python/trailer_pipeline_procedural.py` — процедурная реализация (Python 3)
- `src/java/TrailerPipelineApp.java` — объектно-ориентированная реализация (Java 17/21)
- `sql/schema_postgresql.sql` — физическая модель БД (PostgreSQL 16)
- `tests/test_trailer_pipeline.py` — модульные тесты (`unittest`)
- `docs/` — отчёт, схемы и презентация
- `assets/` — контрольные медиафайлы (Git LFS)

## Запуск

```bash
python src/python/trailer_pipeline_procedural.py
python -m unittest -v tests/test_trailer_pipeline.py
java src/java/TrailerPipelineApp.java
```
