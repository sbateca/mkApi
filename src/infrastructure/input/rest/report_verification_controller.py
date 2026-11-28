from html import escape
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Path, Request
from fastapi.responses import HTMLResponse

from domain.model.report_verification import ReportVerification
from domain.usecase.report_verification_use_case import ReportVerificationUseCase
from infrastructure.configuration.dependencies import get_report_verification_usecase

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
  output { display: block; margin-top: .75rem; }
</style>
</head>
<body><main><h1>Verificación de informes</h1><section>{body}</section></main></body>
</html>"""

FILE_CHECK = """
<label for="pdf">Selecciona un PDF. El archivo permanece en tu dispositivo.</label>
<input id="pdf" type="file" accept="application/pdf,.pdf">
<output id="result" aria-live="polite"></output>
<script>
  const input = document.getElementById("pdf");
  const result = document.getElementById("result");
  input.addEventListener("change", async () => {
    const file = input.files[0];
    result.textContent = "";
    if (!file) return;
    try {
      const digest = await crypto.subtle.digest("SHA-256", await file.arrayBuffer());
      if (input.files[0] !== file) return;
      const hex = Array.from(new Uint8Array(digest), byte => byte.toString(16).padStart(2, "0")).join("");
      if (input.dataset.lookupUrl) {
        window.location.assign(input.dataset.lookupUrl + hex);
        return;
      }
      result.textContent = hex === input.dataset.sha256
        ? "El archivo coincide con el PDF emitido por Microlab."
        : "El archivo no coincide con el PDF emitido para este código.";
    } catch {
      if (input.files[0] === file) result.textContent = "No se pudo comprobar este archivo.";
    }
  });
</script>
"""


VerificationService = Annotated[
    ReportVerificationUseCase, Depends(get_report_verification_usecase)
]
HEADERS = {
    "Cache-Control": "no-store",
    "Referrer-Policy": "no-referrer",
    "X-Robots-Tag": "noindex, nofollow",
}


@router.get("", response_class=HTMLResponse)
async def verification_home(request: Request) -> HTMLResponse:
    return _page(_file_input(request))


@router.get("/hash/{digest}", response_class=HTMLResponse)
async def verify_report_digest(
    request: Request,
    digest: Annotated[str, Path(pattern=r"^[a-f0-9]{64}$")],
    service: VerificationService,
) -> HTMLResponse:
    issue = await service.verify_digest(digest)
    if issue is None:
        return _page(
            '<p class="notice">La huella del archivo no coincide con ningún PDF emitido por Microlab.</p>'
            + _file_input(request),
            status_code=404,
        )
    return _page(
        '<p class="notice">El archivo coincide con un PDF emitido por Microlab.</p>'
        + _verification_details(issue)
        + _file_input(request),
    )


@router.get("/{code}", response_class=HTMLResponse)
async def verify_report(
    request: Request, code: UUID, service: VerificationService
) -> HTMLResponse:
    issue = await service.verify(code)
    if issue is None:
        return _page(
            "<p>No se encontró un informe emitido con este código.</p>"
            + _file_input(request),
            status_code=404,
        )
    return _page(_verification_details(issue) + _file_input(request, issue.sha256))


def _page(body: str, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(
        PAGE.replace("{body}", body), status_code=status_code, headers=HEADERS
    )


def _file_input(request: Request, digest: str | None = None) -> str:
    if digest is None:
        hash_path = request.url_for("verify_report_digest", digest="0" * 64).path
        attribute = (
            f'data-lookup-url="{escape(hash_path.rsplit("/", 1)[0] + "/", quote=True)}"'
        )
    else:
        attribute = f'data-sha256="{escape(digest, quote=True)}"'
    return FILE_CHECK.replace('id="pdf" type=', f'id="pdf" {attribute} type=')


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
