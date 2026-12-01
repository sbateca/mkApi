from celery import Celery

from infrastructure.configuration.settings import get_settings
from infrastructure.output.tasks.task_routes import TASK_ROUTES

celery_app = Celery(
    "mkapi",
    broker=get_settings().celery_broker_url,
    include=["infrastructure.output.tasks.visit_calendar_tasks"],
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    task_ignore_result=True,
    task_routes=TASK_ROUTES,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_connection_timeout=5,
    broker_transport_options={"socket_connect_timeout": 5, "socket_timeout": 5},
)
