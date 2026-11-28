# ITOMS Reusable Engineering Patterns

**Skill:** itoms-fullstack-engineer v1.0.0  
**Authority:** D26 Option 3 — documented templates, shared utilities, coding conventions, reference implementations and consistency checks.

This catalogue standardizes recurring implementation choices without unnecessary abstraction. Prefer existing implementations and shared services before adding another helper. Keep module-specific business rules in their owning module.

## 1. General reuse rules

1. Search the repository for an existing implementation before creating a new abstraction.
2. Reuse shared utilities when their responsibility and contract match the use case.
3. Keep shared utilities small, cohesive, typed where useful, deterministic and independently testable.
4. Keep business rules in the owning service/domain module; do not turn generic helpers into hidden workflows.
5. Prefer explicit inputs/outputs and dependency boundaries over global mutable state.
6. Add a shared pattern when multiple real use cases justify it or when a correctness/security invariant must be shared.
7. Document the contract, failure behavior and example usage of non-obvious shared utilities.
8. Follow existing naming, formatting, import, test and documentation conventions.

## 2. Flask route pattern

**Responsibility:** HTTP boundary only. Parse the request, apply authentication/CSRF and permission guards using established project mechanisms, call a service, and translate the result into an HTTP response.

    @bp.post("/<int:record_id>/action")
    @login_required
    def perform_action(record_id: int):
        payload = request.get_json(silent=True) or {}
        result = record_service.perform_action(
            actor_id=current_user.id,
            record_id=record_id,
            payload=payload,
        )
        return jsonify(result.to_dict()), 200

Adapt decorators, parsing and response contracts to the actual module. Do not put SQL, transaction orchestration or multi-step business rules in routes. Do not trust client-side validation or UI visibility as authorization.

## 3. Service-layer pattern

**Responsibility:** Own business rules and coordinate repositories/shared services. Keep HTTP concepts out of domain decisions where practical.

    @dataclass(frozen=True)
    class ActionResult:
        record_id: int
        status: str

    def perform_action(*, actor_id: int, record_id: int, payload: Mapping[str, object]) -> ActionResult:
        validated = validate_action_payload(payload)
        with database.transaction() as tx:
            record = records_repository.get_for_update(tx, record_id)
            authorize_action(tx, actor_id=actor_id, record=record)
            apply_action_rules(record, validated)
            records_repository.save(tx, record)
            audit_repository.append(tx, build_audit_event(actor_id, record))
        return ActionResult(record_id=record_id, status=record.status)

This is a structural example, not a drop-in implementation. Use the repository's actual connection/transaction APIs. Ensure protected writes and required audit/outbox writes share the intended transaction.

## 4. Repository and native MySQL pattern

- Use dedicated repository/data-access modules and parameterized SQL.
- Keep SQL and row mapping out of Flask routes.
- Bind every untrusted value; allowlist SQL identifiers/sort expressions that cannot be parameter-bound.
- Make transaction ownership explicit. A repository participating in a caller's transaction uses the supplied connection/cursor and does not commit independently.
- Return clear result shapes; distinguish not-found, conflict and database failures.
- Add indexes/constraints through versioned SQL migrations, not runtime ad-hoc DDL.

Reference implementation shape:

    def get_by_id(cursor: MySQLCursor, record_id: int) -> dict[str, object] | None:
        cursor.execute(
            "SELECT record_id, status FROM records WHERE record_id = %s",
            (record_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row is not None else None

Use the project's actual MySQL driver conventions. Never interpolate user-controlled values into SQL strings.

## 5. Transaction pattern

- Define one clear transaction owner for each multi-step use case.
- Pass the transaction connection into participating repositories.
- Commit once after all required writes succeed; roll back the whole unit on failure.
- Keep audit events and transactional outbox rows in the same transaction when atomicity requires it.
- Lock rows in a consistent order; keep transactions short and avoid network calls while locks are held.
- Classify deadlocks/lock timeouts and retry only bounded, safe, idempotent units.
- Do not retry arbitrary integrity or application errors.

Reference lifecycle shape (adapt to the centralized project transaction manager and actual driver):

    connection = pool.get_connection()
    try:
        connection.start_transaction()
        try:
            result = perform_database_work(connection)
            connection.commit()
            return result
        except Exception:
            connection.rollback()
            raise
    finally:
        connection.close()

## 6. Migration pattern

- Use the existing numbered SQL migration convention.
- Make migrations deterministic and safe to rerun according to the migration runner's contract.
- Include constraints, indexes and foreign keys expressing approved integrity rules.
- Review lock duration, table size, backfill strategy and deployment ordering.
- Test on the supported MySQL version and verify migration-runner idempotency.
- Document data impact and rollback/recovery considerations; do not assume every DDL operation is transactionally reversible.

## 7. API contract and error pattern

- Define request fields, response shape, authorization, validation, pagination and error semantics.
- Use consistent HTTP status codes and stable machine-readable error codes.
- Return safe client messages; log useful diagnostic context without secrets or sensitive payloads.
- Include request correlation identifiers using the existing application convention.
- Keep API docs and tests aligned with the route/service contract.

Example error shape (adapt to the established application contract):

    {
      "error": {
        "code": "VALIDATION_ERROR",
        "message": "The request contains invalid fields.",
        "fields": {"title": "This field is required."}
      }
    }

Do not introduce a second competing error envelope into an existing module.

## 8. Validation pattern

Validate at the trust boundary and again in the service where a rule is a business invariant. Normalize only where semantics are clear. Reject unknown or malformed values where appropriate. Keep field-level validation errors separate from unexpected internal failures. Never return stack traces or database details to clients.

## 9. Frontend pattern — Jinja2, Bootstrap and modular JavaScript

- Use existing base templates, macros/partials, design tokens and component conventions.
- Keep markup semantic; associate labels and errors with controls; preserve keyboard and focus behavior.
- Keep JavaScript in focused modules with explicit initialization/cleanup; avoid inline event handlers.
- Use progressive enhancement: core navigation/forms should work without nonessential JavaScript.
- Represent loading, empty, success, validation, denied and network-error states.
- Keep authorization and validation on the server; hiding a control is not access control.
- Do not introduce React, Vue, Tailwind or another frontend stack.

## 10. Testing pattern

| Layer | Typical coverage |
|---|---|
| Unit | Business rules, validation, state transitions and pure transformations |
| Repository/integration | Parameterized query behavior, constraints, transaction commit/rollback |
| API/route | HTTP contract, authentication, permission denial, CSRF, invalid input and errors |
| Frontend | Progressive enhancement, states, accessibility and interactions where tooling permits |
| Regression | Previously fixed defects and adjacent workflow boundaries |

Use deterministic fixtures and isolated test data. Do not weaken tests to make a change pass. Record skipped or blocked checks explicitly.

## 11. Documentation pattern

For each module, keep useful and current documentation:
- module purpose, boundaries and dependencies;
- route/API contract and permission expectations;
- important business rules and state transitions;
- schema/migration references and integrity constraints;
- test commands and representative test cases;
- configuration, worker and operational dependencies;
- known limitations and release gates.

Use docstrings/type hints for non-trivial public interfaces. Add an ADR for meaningful architectural decisions, not routine implementation detail.

## 12. Reusable template — implementation plan

    ## Goal
    [User-visible capability and approved requirement]

    ## Boundaries
    - Route/API:
    - Service/business rules:
    - Repository/schema:
    - UI:
    - Shared services:

    ## Acceptance criteria
    - [ ] Happy path
    - [ ] Validation and boundary cases
    - [ ] Authentication/authorization and CSRF where applicable
    - [ ] Transaction/audit/outbox behavior where applicable
    - [ ] API/UI states and accessibility where applicable

    ## Verification
    - Targeted tests:
    - Integration/database tests:
    - Security checks:
    - Manual checks:
    - Documentation:

## 13. Reusable template — new shared utility

    ## Utility
    [Name and one-sentence responsibility]

    ## Existing alternatives checked
    [Existing helper/service and why it does not fit, if applicable]

    ## Contract
    - Inputs:
    - Outputs:
    - Errors:
    - Side effects:

    ## Consumers
    [Real modules using it]

    ## Tests and documentation
    [Focused tests and usage example]

## 14. Consistency self-check

- [ ] Existing project pattern searched and reused where appropriate.
- [ ] Route, service, repository and UI responsibilities remain separated.
- [ ] Native MySQL SQL is parameterized and transaction ownership is explicit.
- [ ] API validation/error behavior matches established contracts.
- [ ] Security and UI/UX specialist standards are respected.
- [ ] Tests cover meaningful success, failure and authorization boundaries.
- [ ] Documentation and examples match implementation.
- [ ] No unapproved technology, governance layer or architecture enforcement was added.

This is a normal engineering self-check. D26 does not impose a separate mandatory compliance gate or automated architectural enforcement.
