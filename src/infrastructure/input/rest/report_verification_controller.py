from html import escape
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from application.util.constants import (
    CHALLENGE_VERIFICATION_TOKEN_ALIAS,
    CHALLENGE_VERIFICATION_TOKEN_MAX_LENGTH,
)
from domain.exception.challenge_verification_exception import (
    ChallengeVerificationFailedError,
    ChallengeVerificationUnavailableError,
)
from domain.model.report_verification import ReportVerification
from domain.usecase.report_verification_use_case import ReportVerificationUseCase
from infrastructure.configuration.dependencies import get_report_verification_usecase
from infrastructure.configuration.settings import Settings, get_settings
from infrastructure.util.constants import (
    TURNSTILE_REPORT_VERIFICATION_ACTION,
    TURNSTILE_WIDGET_SCRIPT_URL,
)

router = APIRouter(prefix="/verify/reports", tags=["Verificación de informes"])

PAGE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Verificación de informes | Microlab MK</title>
<style>
  body { margin: 0; background: #f6faff; color: #19254a; font: 1rem system-ui, sans-serif; }
  main { max-width: 42rem; margin: 3rem auto; padding: 1.5rem; }
  section { background: white; border: 1px solid #d2dfec; border-radius: 12px; padding: 1.5rem; }
  h1 { color: #1c2876; } dt { font-weight: 650; } dd { margin: 0 0 1rem; }
  a { color: #1c2876; } .notice { font-weight: 650; color: #1c2876; }
  input { display: block; margin-top: .5rem; max-width: 100%; }
  .cf-turnstile, button { margin-top: 1rem; }
  output { display: block; margin-top: .75rem; }
</style>
</head>
<body><main><h1>Verificación de informes</h1><section>{body}</section></main></body>
</html>"""

FILE_CHECK = """
<label for="pdf">Selecciona un PDF. El archivo permanece en tu dispositivo.</label>
<input id="pdf" type="file" accept="application/pdf,.pdf">
{challenge}
<output id="result" aria-live="polite"></output>
<dl id="report-details" hidden></dl>
<script>
  const input = document.getElementById("pdf");
  const result = document.getElementById("result");
  const submit = document.getElementById("verify-pdf");
  const details = document.getElementById("report-details");
  let token = "";
  let pending = false;
  let widgetId;
  const syncButton = () => {
    if (submit) submit.disabled = pending || !token || !input.files[0];
  };
  window.reportVerificationPassed = value => {
    token = value;
    syncButton();
  };
  window.reportVerificationExpired = () => {
    token = "";
    syncButton();
  };
  window.reportVerificationFailed = () => {
    window.reportVerificationExpired();
    result.textContent = "No se pudo cargar la comprobación de seguridad. Recarga la página para reintentar.";
  };
  window.renderReportVerification = () => {
    const widget = document.getElementById("report-challenge");
    widgetId = window.turnstile.render(widget, {
      sitekey: widget.dataset.sitekey,
      action: widget.dataset.action,
      language: "es",
      size: "flexible",
      callback: window.reportVerificationPassed,
      "expired-callback": window.reportVerificationExpired,
      "error-callback": window.reportVerificationFailed
    });
  };
  async function checkFile() {
    const file = input.files[0];
    result.textContent = "";
    details.hidden = true;
    details.replaceChildren();
    if (!file) return;
    const challengeToken = token;
    if (submit) {
      if (!challengeToken || pending) return;
      pending = true;
      input.disabled = true;
      syncButton();
    }
    try {
      const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
      if (input.files[0] !== file) return;
      const hex = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
      if (input.dataset.lookupUrl) {
        const url = input.dataset.lookupUrl + hex;
        if (!submit) {
          window.location.assign(url);
          return;
        }
        const response = await fetch(url, {
          method: "POST",
          headers: {"Content-Type": "application/json"},
          body: JSON.stringify({"{token_alias}": challengeToken})
        });
        const data = await response.json();
        result.textContent = data.message || "No se pudo comprobar este archivo.";
        if (response.ok && data.report) {
          for (const [label, value] of [
            ["Informe", data.report.reportNumber],
            ["Versión", data.report.version],
            ["Emisión", data.report.issuedAt],
            ["Estado", data.report.status]
          ]) {
            const term = document.createElement("dt");
            const description = document.createElement("dd");
            term.textContent = label;
            description.textContent = value;
            details.append(term, description);
          }
          details.hidden = false;
        }
        return;
      }
      result.textContent = hex === input.dataset.sha256
        ? "El archivo coincide con el PDF emitido por Microlab."
        : "El archivo no coincide con el PDF emitido para este código.";
    } catch {
      if (input.files[0] === file) result.textContent = "No se pudo comprobar este archivo.";
    } finally {
      if (submit) {
        pending = false;
        input.disabled = false;
        window.reportVerificationExpired();
        if (widgetId !== undefined) window.turnstile.reset(widgetId);
      }
    }
  }
  input.addEventListener("change", () => {
    if (!submit) {
      checkFile();
      return;
    }
    result.textContent = "";
    details.hidden = true;
    syncButton();
  });
  if (submit) submit.addEventListener("click", checkFile);
</script>
{widget_script}
"""


VerificationService = Annotated[
    ReportVerificationUseCase, Depends(get_report_verification_usecase)
]
VerificationSettings = Annotated[Settings, Depends(get_settings)]
CHALLENGE_UNAVAILABLE = (
    "La comprobación de seguridad no está disponible. Inténtalo más tarde."
)
CHALLENGE_FAILED = "Completa la comprobación de seguridad e inténtalo de nuevo."
DIGEST_MATCHED = "El archivo coincide con un PDF emitido por Microlab."
DIGEST_NOT_FOUND = (
    "La huella del archivo no coincide con ningún PDF emitido por Microlab."
)


class ReportChallengeRequest(BaseModel):
    turnstile_token: str | None = Field(
        default=None,
        alias=CHALLENGE_VERIFICATION_TOKEN_ALIAS,
        min_length=1,
        max_length=CHALLENGE_VERIFICATION_TOKEN_MAX_LENGTH,
    )


HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
}


@router.get("", response_class=HTMLResponse)
async def verification_home(
    request: Request, settings: VerificationSettings
) -> HTMLResponse:
    return _page(_file_input(request, settings))


@router.get("/hash/{digest}", response_class=HTMLResponse)
async def verify_report_digest(
    request: Request,
    digest: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")],
    service: VerificationService,
    settings: VerificationSettings,
) -> HTMLResponse:
    if settings.report_turnstile_enabled:
        status = 400 if settings.report_turnstile_configured else 503
        notice = f'<p class="notice">{CHALLENGE_FAILED}</p>' if status == 400 else ""
        return _page(notice + _file_input(request, settings), status_code=status)
    issue = await service.verify_digest(digest)
    if issue is None:
        return _page(
            f'<p class="notice">{DIGEST_NOT_FOUND}</p>'
            + _file_input(request, settings),
            status_code=404,
        )
    return _page(
        f'<p class="notice">{DIGEST_MATCHED}</p>'
        + _verification_details(issue)
        + _file_input(request, settings),
    )


@router.post("/hash/{digest}")
async def verify_report_digest_with_challenge(
    digest: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")],
    body: ReportChallengeRequest,
    service: VerificationService,
) -> JSONResponse:
    try:
        issue = await service.verify_digest(digest, body.turnstile_token)
    except ChallengeVerificationFailedError:
        return JSONResponse(
            {"message": CHALLENGE_FAILED}, status_code=400, headers=HEADERS
        )
    except ChallengeVerificationUnavailableError:
        return JSONResponse(
            {"message": CHALLENGE_UNAVAILABLE}, status_code=503, headers=HEADERS
        )
    if issue is None:
        return JSONResponse(
            {"message": DIGEST_NOT_FOUND}, status_code=404, headers=HEADERS
        )
    return JSONResponse(
        {
            "message": DIGEST_MATCHED,
            "report": {
                "reportNumber": issue.report_number,
                "version": issue.version,
                "issuedAt": issue.issued_at.strftime("%d/%m/%Y %H:%M UTC"),
                "status": "Vigente" if issue.is_current else "Sustituido",
            },
        },
        headers=HEADERS,
    )


@router.get("/{code}", response_class=HTMLResponse)
async def verify_report(
    request: Request,
    code: UUID,
    service: VerificationService,
    settings: VerificationSettings,
) -> HTMLResponse:
    issue = await service.verify(code)
    if issue is None:
        return _page(
            "<p>No se encontró un informe emitido con este código.</p>"
            + _file_input(request, settings),
            status_code=404,
        )
    return _page(
        _verification_details(issue) + _file_input(request, settings, issue.sha256)
    )


def _page(body: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(
        PAGE.replace("{body}", body), status_code=status_code, headers=HEADERS
    )


def _file_input(request: Request, settings: Settings, digest: str | None = None) -> str:
    challenge = ""
    widget_script = ""
    if digest is None and settings.report_turnstile_enabled:
        if not settings.report_turnstile_configured:
            return f'<p class="notice">{CHALLENGE_UNAVAILABLE}</p>'
        site_key = escape(
            settings.report_verification_turnstile_site_key.strip(), quote=True
        )
        challenge = (
            f'<div id="report-challenge" class="cf-turnstile" data-sitekey="{site_key}" '
            f'data-action="{TURNSTILE_REPORT_VERIFICATION_ACTION}"></div>'
            '<button id="verify-pdf" type="button" disabled>Verificar PDF</button>'
        )
        widget_script = (
            f'<script src="{TURNSTILE_WIDGET_SCRIPT_URL}?onload=renderReportVerification'
            '&amp;render=explicit" async defer></script>'
        )
    if digest is None:
        hash_path = request.url_for("verify_report_digest", digest="0" * 64).path
        attribute = (
            f'data-lookup-url="{escape(hash_path.rsplit("/", 1)[0] + "/", quote=True)}"'
        )
    else:
        attribute = f'data-sha256="{escape(digest, quote=True)}"'
    return (
        FILE_CHECK.replace('id="pdf" type=', f'id="pdf" {attribute} type=')
        .replace("{challenge}", challenge)
        .replace("{token_alias}", CHALLENGE_VERIFICATION_TOKEN_ALIAS)
        .replace("{widget_script}", widget_script)
    )


def _verification_details(issue: ReportVerification) -> str:
    report_number = escape(issue.report_number)
    emitted = escape(issue.issued_at.strftime("%d/%m/%Y %H:%M UTC"))
    state = "Vigente" if issue.is_current else "Sustituido"
    return f"""
<dl>
<dt>Informe</dt><dd>{report_number}</dd>
<dt>Versión</dt><dd>{issue.version}</dd>
<dt>Emisión</dt><dd>{emitted}</dd>
<dt>Estado</dt><dd>{state}</dd>
</dl>"""
