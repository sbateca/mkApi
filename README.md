# mkApi

mkApi is the FastAPI backend for Microlab Workspace. It manages laboratory
catalogs, clients, samples, tests, and reports. It enforces role-based access,
generates official report PDFs, and provides a public document verifier.

## Local development

### Docker

Docker Compose starts mkApi, PostgreSQL, the OpenTelemetry Collector, and
LocalStack S3. Create an ignored `.env.dev` from `.env.example` and set
`JWT_SECRET_KEY` to a random value of at least 32 characters. Generate one with
`openssl rand -hex 32`. Keep a single definition for each environment variable
and replace any credentials or placeholder values before enabling an integration.
For local development without Turnstile, set both requirement flags
(`TURNSTILE_REQUIRED` and `REPORT_VERIFICATION_TURNSTILE_REQUIRED`) to `false` and leave the Turnstile keys empty.

```sh
make docker-up-localstack
make docker-migrate
```

Open [Swagger UI](http://localhost:8000/docs) or the
[public report verifier](http://localhost:8000/verify/reports).
`make docker-up-dev` starts the same services in the foreground.
`make docker-logs` follows the API stack logs. PostgreSQL is published on host
port `5433` by default and is reachable as `postgres:5432` inside Compose.

To stop the development stack, including LocalStack, use the same Compose files:

```sh
docker compose --env-file .env.dev -f compose.yml -f compose.localstack.yml down
```

### Run with Poetry

The project uses Python 3.14, Poetry, PostgreSQL, SQLAlchemy, asyncpg, Alembic,
Casbin, ReportLab, and boto3. With a reachable PostgreSQL database, set
`DATABASE_URL` (for example,
`postgresql+asyncpg://postgres:password@127.0.0.1:5433/microlab`) and
`JWT_SECRET_KEY` in `.env.dev`.

```sh
poetry install
make migrate
make run
```

The API reads process environment variables. The Makefile loads `.env.dev` for
direct runs and passes it to Compose for development. Use
`make run ENV_FILE=.env.local` for a different file. For direct runs with
LocalStack, configure `REPORT_PDF_ENDPOINT_URL=http://127.0.0.1:4566` and the
bucket and region from your local S3 setup, along with LocalStack test credentials
in the process environment.

## API overview

The authenticated business resources are `/clients`, `/samples`, `/sample-types`,
`/tests`, `/test-types`, `/analytes`, `/analysis-methods`, `/criteria`,
`/users`, `/roles`, and `/reports`. See `/docs` or `/openapi.json` for the
request and response schemas.

- `GET /{resource}/actions` returns the collection-level `create` decision.
  List and detail responses include per-record decisions in `actions`, each
  with `allowed`, `code`, and `reason`.
- `GET /samples?hasReport=false` lists accessible samples without a report.
  A draft already occupies its sample. `hasReport=true` selects samples with a report.
  Omitting the filter returns all accessible samples.
- Tests are created through reports. A test linked to a report cannot be
  edited or deleted through the standalone test routes.
- Analyte names are unique within a test type. The same name can be used under
  different test types.

### Authentication and authorization

| Endpoint | Behavior |
| --- | --- |
| `POST /auth/login` | Issues access and refresh tokens after validating credentials and any required Turnstile challenge. |
| `POST /auth/refresh` | Rotates the refresh token. |
| `POST /auth/logout` | Revokes the current refresh-token family. |
| `GET /auth/me` | Returns the stored profile for the bearer access token, including roles and client ID. |

Access tokens are short-lived. Refresh tokens are stored as hashes, and reuse
of an already rotated token revokes its associated session family.

Casbin enforces permissions using the [versioned policy](src/infrastructure/output/authorization/policies/policy.csv).
Administrators have full authorization. Technical directors manage laboratory
resources and approve reports. Analysts can create and edit draft reports.
Receptionists can register clients and samples. Client users can read their own
client, samples, tests, and reports. Every role has permission to download an
approved report within its scope. The API enforces permissions and business
rules when executing each operation.

### Report lifecycle

| Endpoint | Behavior |
| --- | --- |
| `POST /reports` | Creates a draft for a sample. A sample with an existing report returns `409 REPORT_ALREADY_EXISTS`. |
| `GET /reports` and `GET /reports/{report_id}` | Return expanded samples and tests, with permission decisions for each report. |
| `PUT /reports/{report_id}` | Updates a draft. The submitted tests are the final ordered list. |
| `DELETE /reports/{report_id}` | Deletes a draft and its owned tests. The sample is kept. |
| `PATCH /reports/{report_id}/approve` | Approves a draft and captures the data that will appear in the official PDF. |
| `GET /reports/{report_id}/download` | Downloads the official PDF for an approved report, subject to download permissions. |

Create and update take an ordered array of test objects in `testIds`:

```json
{
  "reportNumber": "FE 3157 - 361",
  "reportDate": "2026-11-27",
  "status": "draft",
  "sampleId": "ce59c2ba-c7f2-4df5-a8db-7dd74b7381a9",
  "testIds": [
    {
      "id": "025494db-6dd1-441e-bd83-70ef72e405bf",
      "testTypeId": "099ab89c-0aeb-488c-809b-441204163827",
      "analysisMethodId": "af0609fa-9793-4633-9d97-1aee2668997a",
      "analyteId": "f4a66c76-b3c2-470c-a434-60b9312dac6a",
      "criteriaId": "4da4c53c-7361-432c-b91c-e9d5f7bd9ff6",
      "sampleId": "ce59c2ba-c7f2-4df5-a8db-7dd74b7381a9",
      "result": "Less than 1 CFU / 100 mL"
    }
  ]
}
```

The request schema still requires `status`. Creation always sets it to
`draft`, and editing preserves the saved status. Approval uses the dedicated
route. Response statuses use lowercase values. An update creates new tests,
updates retained tests, and deletes removed tests and their links in one
transaction. The server rejects duplicate test IDs, and an empty test list is
valid.

### Official PDFs and public verification

The first authorized download generates the PDF from the approved snapshot,
adds a QR code, stores the file privately in S3, and records the SHA-256 of the
final bytes in PostgreSQL. Subsequent downloads return the stored file after
checking its digest. For reports approved before snapshot support was added, the
first download captures the data available at that time.

- `GET /verify/reports` opens the public file verifier. The browser computes
  SHA-256 and sends only the digest. The PDF stays on the user's device.
- `GET /verify/reports/{code}` opens the page linked from the QR. It shows the
  report number, version, issue date, and validity, with an option to compare
  a PDF against that issuance.
- `GET /verify/reports/hash/{digest}` returns the lookup as HTML when Turnstile
  is disabled. With Turnstile enabled, the browser uses
  `POST /verify/reports/hash/{digest}` with `{"turnstileToken":"…"}`.
  The QR page stays public.

Set `REPORT_VERIFICATION_BASE_URL` to the public HTTPS API address before
issuing reports for external recipients. Local development defaults to
`http://localhost:8000`. The URL is embedded in the emitted PDF.

## Configuration

| Setting | Purpose |
| --- | --- |
| `JWT_ALGORITHM`, `JWT_EXPIRATION_SECONDS`, `REFRESH_TOKEN_EXPIRATION_SECONDS` | Token defaults are `HS256`, 900 seconds, and 2,592,000 seconds. |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins. |
| `LOCAL_REPORT_PDF_BUCKET`, `LOCAL_REPORT_PDF_REGION`, `LOCAL_REPORT_PDF_ENDPOINT_URL` | LocalStack Compose settings. Defaults are `mkapi-report-pdfs`, `us-east-1`, and `http://localstack:4566`. The endpoint is resolved from the API container. |
| `REPORT_PDF_BUCKET`, `REPORT_PDF_REGION`, `REPORT_PDF_ENDPOINT_URL` | Storage settings for the API outside the LocalStack Compose override. Leave the endpoint empty for AWS S3. |
| `TURNSTILE_REQUIRED`, `TURNSTILE_SECRET_KEY`, `TURNSTILE_HOSTNAME` | Login challenge configuration. A required challenge needs a valid secret. Set the hostname if the response must match a specific frontend host. |
| `REPORT_VERIFICATION_TURNSTILE_REQUIRED`, `REPORT_VERIFICATION_TURNSTILE_SITE_KEY`, `REPORT_VERIFICATION_TURNSTILE_SECRET_KEY`, `REPORT_VERIFICATION_TURNSTILE_HOSTNAME` | Separate configuration for public PDF lookup. Enable it with both keys configured. Set the hostname to the host serving the verifier. |
| `TURNSTILE_SITEVERIFY_URL` | Shared verification service URL for both challenges. |

The local Compose override creates the bucket at startup. For an activated
LocalStack Pro instance, set `LOCALSTACK_AUTH_TOKEN` in `.env.dev` and run
`make docker-up-localstack-licensed`. This mode uses a separate storage volume.

For AWS, supply runtime credentials or an IAM role through the deployment
environment. The API needs `s3:GetObject` and `s3:PutObject` for its
`reports/` prefix and `s3:ListBucket` to distinguish a missing object from
an access error. Provision the bucket separately and keep it private.

## Architecture and maintenance

- `src/domain/api` defines input ports. `src/domain/spi` defines output ports.
  `src/domain/usecase` holds authorization and business workflows.
- `src/application` contains DTOs, handlers, and mappers.
- `src/infrastructure/input/rest` contains the HTTP adapters.
  `src/infrastructure/output` contains the PostgreSQL, PDF, S3, Casbin, and
  security adapters. `src/infrastructure/configuration/dependencies.py` wires
  their implementations.
- `make revision m="describe change"` creates an Alembic revision.
  `make migrate` applies all pending migrations. Use `make current` and
  `make history` to inspect migration state, and `make downgrade` to revert
  one revision in the configured environment.
- Run `make test` for the test suite, `make test-coverage` for coverage, and
  `make quality` for lint and formatting checks.

## Sample collection visits and Google Calendar

`POST /visits` schedules a sample collection visit with a client, an internal
collector, a location, and a timezone-aware start and end. Use
`PUT /visits/{id}` to reschedule it and `DELETE /visits/{id}` to cancel it.
Pass `visitId` to `POST /samples` to register a sample from the visit. A visit
can produce several samples for the same client. Apply the database migrations
before enabling this feature.

1. Enable the [Google Calendar API](https://developers.google.com/workspace/calendar/api/guides/overview)
   in a Google Cloud project and configure an OAuth client.
2. Share the target calendar with the Google account that authorizes the
   integration. Give the account permission to make changes to events.
3. Complete [offline OAuth authorization](https://developers.google.com/identity/protocols/oauth2/web-server#offline)
   for that account with the `https://www.googleapis.com/auth/calendar.events`
   scope. Save the resulting refresh token as a secret.
4. Set `GOOGLE_CALENDAR_ID`, `GOOGLE_CALENDAR_CLIENT_ID`,
   `GOOGLE_CALENDAR_CLIENT_SECRET`, and `GOOGLE_CALENDAR_REFRESH_TOKEN` in the
   API environment. Set `VISIT_APP_BASE_URL` to add a workspace link to each event.
   Override `GOOGLE_CALENDAR_TOKEN_URL` and `GOOGLE_CALENDAR_API_URL` to use
   different OAuth token and Calendar API endpoints.

The API saves each visit and schedules its Calendar job in `background_jobs`
in the same transaction, then delivers a PostgreSQL notification on commit. The worker subscribes before checking persisted work at startup
and after reconnecting. It waits for a notification when the queue is empty
and schedules its next check from the earliest persisted retry time.
Updates keep the same Google Calendar event ID, and cancellations remove the
event. Failed Google requests are retried. When Calendar credentials are absent,
visits can still be scheduled and their synchronization stays pending.


### Celery worker

Run `make docker-up-celery` to start the API, Redis, and the Calendar worker
with the local Docker stack. The Compose override sets `CELERY_BROKER_URL`;
for another deployment, configure that variable in both the API and the worker
and run `PYTHONPATH=src celery -A infrastructure.output.tasks.celery_app:celery_app worker --queues=calendar`.
The worker also needs the database and Google Calendar settings. Without the
broker setting, the API handles pending Calendar work with its local worker.

The `background_jobs` table records the job type, subject ID, revision, and
next attempt. The API publishes the visit ID when the job is due. Celery
delegates synchronization to `VisitCalendarSyncUseCase`. The worker serializes
Google calls for each visit, releases the database transaction before calling
Google, and commits the result only if the job still has the revision it
processed. Failed publications can be retried from PostgreSQL.

For an existing deployment, stop the API and Calendar worker before applying
migration `2c317dd7af01`, then start both with the updated code. The migration
copies pending Calendar jobs and their retry times before removing the legacy
column from `visits`.
