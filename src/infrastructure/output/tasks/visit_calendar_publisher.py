from uuid import UUID

from infrastructure.output.tasks.celery_app import celery_app
from infrastructure.output.tasks.task_routes import SYNC_VISIT_TASK


def publish_pending_visit(visit_id: UUID) -> None:
    celery_app.send_task(SYNC_VISIT_TASK, args=(str(visit_id),), retry=False)
