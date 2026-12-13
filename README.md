# Payment Gateway

A payment gateway that lets a merchant process a card payment through an acquiring bank and retrieve it later. Built with Python 3.14 and FastAPI for the Checkout.com Payment Gateway challenge.

- `POST /payments` validates the payment and sends it to the bank. The result is **Authorized** or **Declined**. An invalid request is **Rejected**: the bank is not called.
- `GET /payments/{id}` returns a payment processed earlier, with only the last four digits of the card.

## Running it

Docker is the only requirement: Python, Poetry and every tool run in containers.

| Command | What it does |
|---|---|
| `make up` | builds and starts the API on http://localhost:8000 and the bank simulator on :8080 |
| `make down` | stops everything |
| `make logs` | follows the API logs (JSON, one line per event) |
| `make test` | runs the unit and API tests (no simulator needed) |
| `make test-integration` | starts the bank simulator and runs the end-to-end tests against it |
| `make lint` | ruff (lint and formatting) and mypy in strict mode; changes nothing |
| `make format` | applies ruff fixes and formatting |
| `make lock` | regenerates `poetry.lock` after a dependency change |

The interactive API documentation is at http://localhost:8000/docs once the API is up.

```bash
make up
curl -X POST localhost:8000/payments -H 'Content-Type: application/json' -d '{
  "card_number": "2222405343248877",
  "expiry_month": 4,
  "expiry_year": 2030,
  "currency": "GBP",
  "amount": 1050,
  "cvv": "123"
}'
```

The bank simulator decides from the **last digit of the card number**: odd gives Authorized, even gives Declined, and 0 makes the bank fail (the gateway then answers 502).

Configuration comes from environment variables, set in `docker-compose.yml`:

| Variable | Default | Meaning |
|---|---|---|
| `BANK_BASE_URL` | none, required | the bank's base URL; the API refuses to start without it |
| `BANK_TIMEOUT_SECONDS` | `5` | the timeout of each call to the bank |

The repository also has a VS Code Dev Container (`.devcontainer/`), so the editor uses the interpreter and the tools of the `test` image.

## API

### `POST /payments`

| Field | Type | Rule |
|---|---|---|
| `card_number` | string | 14 to 19 digits |
| `expiry_month` | integer | 1 to 12 |
| `expiry_year` | integer | with `expiry_month`, not in the past |
| `currency` | string | `USD`, `GBP` or `EUR` |
| `amount` | integer | strictly positive, in minor currency units: `1050` is 10.50 |
| `cvv` | string | 3 or 4 digits |

All fields are required, integers must be JSON integers (`"1050"` is refused), and unknown fields are refused.

| Outcome | Status | Body |
|---|---|---|
| Authorized or Declined | `201` | the payment, see below |
| Rejected (invalid request) | `422` | `{"status": "Rejected", "errors": [{"field": "cvv", "message": "String should match pattern '^[0-9]{3,4}$'"}]}` |
| The outcome could not be confirmed | `502` | `{"message": "The payment outcome could not be confirmed: the bank may have authorized it. Do not retry automatically; contact support with the X-Request-ID of this response."}` |

```json
{
  "id": "440385ba-03b5-48ee-9e84-53188b204b94",
  "status": "Authorized",
  "last_four_card_digits": "8877",
  "expiry_month": 4,
  "expiry_year": 2030,
  "currency": "GBP",
  "amount": 1050
}
```

### `GET /payments/{id}`

`200` with the same body as above, or `404` `{"message": "Payment not found"}`.

Every response carries an `X-Request-ID` header. The same id is on every log line written while serving the request, so a merchant can quote it to support.

## Design

A hexagonal architecture, kept small and without a dependency injection framework.

![Architecture: the HTTP API calls the core, the core calls two ports, adapters implement the ports](docs/architecture.svg)

- **The core** (`core/`: `service.py` and `domain/`) holds the business logic. It knows nothing about HTTP, the bank's format or the storage, and imports nothing from `api/` or `adapters/`.
- **The ports** are the two interfaces the core needs, in `core/ports.py`. The core calls them without knowing which implementation is behind.
- **The adapters** connect the core to the outside world: `api/` receives the merchant's requests, `adapters/` implements the ports for the bank and the storage.
- **`main.py`** builds the real `SimulatorBankClient` and passes it to `create_app` (`app.py`), which wires everything. Tests pass a fake bank instead.

How a `POST /payments` flows, and where each outcome comes from:

```mermaid
sequenceDiagram
    participant M as Merchant
    participant A as API (routes)
    participant S as PaymentService
    participant B as SimulatorBankClient
    participant Bank as Bank simulator
    participant R as Repository

    M->>A: POST /payments
    Note over A: invalid body: 422 Rejected
    A->>S: process(AuthorizationRequest)
    Note over S: card expired: 422 Rejected
    S->>B: authorize(request)
    B->>Bank: POST /payments (expiry_date MM/YYYY)
    Bank-->>B: authorized, declined or 503
    Note over B: error, timeout or bad reply: 502
    B-->>S: AuthorizationResult
    S->>R: save(Payment), last four digits only
    S-->>A: Payment
    A-->>M: 201 Authorized or Declined
```

Every error is turned into its HTTP response in one place, `api/errors.py`.

**Why this split:** a real database or another acquiring bank is a new adapter implementing the same port, with no change to the core or the API. And each part is tested alone: the core with a fake bank and repository, the bank client with a mocked HTTP transport, the API with a fake bank.

## Decisions and assumptions

- **Rejected is not a stored status.** A rejected request is answered with `422` and the bank is not called, so no payment exists. Only Authorized and Declined payments are stored and can be retrieved.
- **A declined payment is a `201`.** `Declined` means the bank explicitly refused the card. It is a normal outcome, not a client error: the payment is created and can be retrieved.
- **Validation happens twice.** The API schema checks the request, and the domain objects enforce the same rules in their constructors, from shared constants. An invalid object cannot exist in the domain.
- **A card is valid until the end of its expiry month**, checked against today's date in UTC.
- **The amount must be strictly positive.** The challenge only says "integer"; a zero or negative payment makes no sense here.
- **Three currencies** (USD, GBP, EUR), as the challenge allows at most three.
- **The bank call is never retried.** It is not idempotent, so a retry could charge the card twice. Any non-200 answer, timeout, connection error or unreadable reply gives `502`, and nothing is stored by the gateway.
- **`502` means the outcome could not be confirmed, not that the payment failed.** After a timeout or an unreadable reply, the bank may have authorized the payment. The message says so, and tells the merchant not to retry automatically, since nothing protects against a duplicate charge, and to contact support with the `X-Request-ID`. Support can find the request in the logs, but the real outcome needs a reconciliation with the bank: production would add idempotency and reconciliation, see below.
- **A malformed payment id gives `404`, not `422`.** Checkout's own API documents only `200`, `401`, `403`, `404` and `429` for this route: an id that is not a UUID simply matches no payment.
- **The card number and the CVV are never stored, logged or returned.** The payment keeps only the last four digits. The `422` body is built from field names and messages only: FastAPI's default would echo the values received, card number included. Tests check the responses and the logs.
- **The bank's authorization code is stored but not returned**: the merchant does not need it.
- **The request id is always generated by the API.** A client-provided `X-Request-ID` is ignored, as Stripe and Checkout do with their own request ids. The header name is the common `X-Request-ID` rather than Checkout's `Cko-Request-Id`.
- **The storage is in memory.** It is lost on restart and not shared between processes: run a single worker (uvicorn's default).

## Testing

- **Unit tests** cover the domain rules and their edge cases, the service with a fake bank and repository, and the bank client with a mocked HTTP transport (authorized, declined, error status, timeout, unreadable reply).
- **API tests** call the app in-process (`TestClient`) with a fake bank: status codes, response bodies, validation, error formats, and the absence of card data in responses and logs.
- **Integration tests** run the whole app with the real bank client against the simulator, one card per outcome (Authorized, Declined, bank failure).

`make test` runs the first two groups; `make test-integration` runs the last one.

## What production would need

- **Idempotency**: an idempotency key on `POST /payments` (as Checkout's `Cko-Idempotency-Key`), so that a merchant can safely retry after a timeout, and reconciliation with the bank for unknown outcomes.
- **Persistent storage** (a database) instead of memory, which also allows several instances.
- **Merchant authentication** (API keys), and each merchant only sees its own payments.
- **The `request_id` in error bodies**, as Checkout does, so the merchant can quote it even without reading the headers.
- **Metrics and tracing** (OpenTelemetry), alerts on the bank error rate and latency, and a readiness check.
- **PCI DSS scope**: TLS everywhere, card data encrypted or tokenized as soon as it enters the system, and limited access to the services that see it.
- **Rate limiting**, and a circuit breaker on the bank client so that a failing bank does not exhaust the gateway.
