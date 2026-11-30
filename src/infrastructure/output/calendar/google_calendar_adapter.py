import json
from asyncio import to_thread
from time import monotonic
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from domain.model.visit import Visit
from domain.spi.visit_ports import CalendarSyncError


class GoogleCalendarAdapter:
    def __init__(
        self,
        calendar_id: str,
        client_id: str,
        secret: str,
        refresh_token: str,
        app_url: str,
        *,
        token_url: str,
        calendar_url: str,
    ):
        self.token_url = token_url
        self.events_url = (
            f"{calendar_url.rstrip('/')}/{quote(calendar_id, safe='')}/events"
        )
        self.credentials = {
            "client_id": client_id,
            "client_secret": secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
        self.app_url = app_url.rstrip("/")
        self._token = ""
        self._expires = 0.0

    async def sync(self, visit: Visit) -> None:
        try:
            await to_thread(self._sync, visit)
        except (OSError, ValueError, KeyError) as exc:
            raise CalendarSyncError() from exc

    def _sync(self, visit: Visit) -> None:
        event_url = f"{self.events_url}/{visit.calendar_event_id}"
        if visit.cancelled:
            self._send("DELETE", event_url, accepted={404, 410})
            return
        schedule = visit.schedule
        details = f"Recolector: {visit.collector_name}"
        if self.app_url:
            details += f"\n{self.app_url}/visits?visit={visit.id}"
        event = {
            "summary": f"Recolección de muestras · {visit.client_name}",
            "location": schedule.location,
            "description": details,
            "start": {
                "dateTime": schedule.starts_at.isoformat(),
                "timeZone": "America/Bogota",
            },
            "end": {
                "dateTime": schedule.ends_at.isoformat(),
                "timeZone": "America/Bogota",
            },
        }
        if self._send("PATCH", event_url, event, accepted={404}) == 404:
            body = {**event, "id": visit.calendar_event_id}
            if self._send("POST", self.events_url, body, accepted={409}) == 409:
                self._send("PATCH", event_url, event)

    def _access_token(self) -> str:
        if monotonic() >= self._expires:
            request = Request(
                self.token_url, data=urlencode(self.credentials).encode(), method="POST"
            )
            with urlopen(request, timeout=8) as response:
                token = json.load(response)
            self._token = token["access_token"]
            self._expires = monotonic() + max(0, int(token["expires_in"]) - 30)
        return self._token

    def _send(
        self, method: str, url: str, body: dict | None = None, *, accepted=frozenset()
    ) -> int:
        request = Request(
            url,
            data=json.dumps(body).encode() if body is not None else None,
            headers={
                "Authorization": f"Bearer {self._access_token()}",
                "Content-Type": "application/json",
            },
            method=method,
        )
        try:
            with urlopen(request, timeout=8) as response:
                return response.status
        except HTTPError as error:
            if error.code == 401:
                self._expires = 0
            if error.code in accepted:
                return error.code
            raise
