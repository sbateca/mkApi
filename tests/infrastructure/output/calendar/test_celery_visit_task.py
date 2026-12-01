from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

from infrastructure.output.tasks import visit_calendar_tasks as tasks
from infrastructure.output.tasks.celery_app import celery_app
from infrastructure.output.tasks.task_routes import SYNC_VISIT_TASK


def test_calendar_task_passes_the_visit_id_to_the_use_case(monkeypatch):
    visit_id = uuid4()
    use_case = MagicMock(execute=AsyncMock(return_value=True))
    monkeypatch.setattr(tasks, "build_visit_calendar", lambda _settings: object())
    monkeypatch.setattr(
        tasks, "VisitCalendarSyncUseCase", MagicMock(return_value=use_case)
    )
    monkeypatch.setattr(tasks, "engine", MagicMock(dispose=AsyncMock()))

    route = celery_app.amqp.router.route({}, SYNC_VISIT_TASK)
    assert route["queue"].name == "calendar"
    celery_app.loader.import_default_modules()
    celery_app.tasks[SYNC_VISIT_TASK].apply(args=(str(visit_id),), throw=True)
    use_case.execute.assert_awaited_once_with(visit_id)
    tasks.engine.dispose.assert_awaited_once()


def test_publisher_sends_the_visit_id_by_task_name(monkeypatch):
    from infrastructure.output.tasks.visit_calendar_publisher import (
        publish_pending_visit,
    )

    visit_id = uuid4()
    send_task = MagicMock()
    monkeypatch.setattr(celery_app, "send_task", send_task)

    publish_pending_visit(visit_id)

    send_task.assert_called_once_with(
        SYNC_VISIT_TASK, args=(str(visit_id),), retry=False
    )
