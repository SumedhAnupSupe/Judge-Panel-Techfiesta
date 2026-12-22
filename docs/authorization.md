# Authorization

BE-05 adds shared FastAPI dependencies for role checks and record ownership.

## Current principal

Use `get_current_principal` for any authenticated endpoint. It validates the HTTP-only session cookie, decodes the token, and confirms that the referenced admin or judge still exists.

## Role restrictions

- Use `require_admin` for rubric administration, global monitoring, reopening, and exports.
- Use `require_judge` for judge-only operations.
- A role mismatch returns HTTP 403.
- Missing, invalid, expired, or stale sessions return HTTP 401.

Example:

```python
@router.post("/rubrics")
def create_rubric(
    principal: Principal = Depends(require_admin),
):
    ...
```

## Ownership restrictions

- Use `get_authorized_assignment` for endpoints addressed by assignment ID.
- Use `get_authorized_evaluation` for endpoints addressed by evaluation ID.
- Admins may access any assignment or evaluation.
- Judges may access only records whose assignment belongs to their authenticated judge ID.
- Missing and foreign-owned records both return HTTP 404, avoiding disclosure that another judge's record exists.

Example:

```python
@router.get("/assignments/{assignment_id}")
def read_assignment(
    assignment: Assignment = Depends(get_authorized_assignment),
):
    ...
```

Do not load an assignment or evaluation directly from a path ID in a judge-facing endpoint and then return or mutate it. Resolve it through the ownership dependency first. For nested resources such as evaluation marks, authorize the parent evaluation before reading or changing child records.

## Tests

`tests/test_authorization.py` covers unauthenticated access, role allow/deny behavior, assignment ownership, and evaluation query scoping. When domain endpoints are added, their route-level tests should also exercise the dependencies through FastAPI's dependency overrides and verify both read and mutation paths.
