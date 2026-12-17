# 0010. Layered security, tested with consumer identities

- **Status:** Accepted
- **Date:** 2026-12-13
- **Source:** PRD §13

## Context

The platform holds finance, HR and customer data with different audiences.

## Decision

Microsoft Entra ID for identity, then least-privilege workspace roles, OneLake security,
Warehouse permissions, and dynamic RLS and OLS in semantic models.

**Who gets what**

| Entra ID group | Workspace role | Access |
|---|---|---|
| Builders | In `RCD_DEV` and `RCD_QA` only | Everything in those environments |
| Production admins and the deployment service principal | In `RCD_PRD` | Everything |
| Report users | None | Reports through an app, filtered by RLS |

Builders have no standing access to production.

**Row-level security roles**

- **Store:** a user sees the stores listed for them in `DimUserAccess`.
- **All stores:** finance and executives. No special store key is used.

**Sensitive data**

Tax IDs (`cpf_or_cnpj`), email addresses, phone numbers and salaries are **not loaded into
Gold** until a report needs them. Bronze and Silver keep them, visible only to people with a
workspace role.

RLS is tested with real consumer identities. Workspace admins, members and contributors are
not filtered by semantic model RLS, so a test under those accounts proves nothing.

## Alternatives considered

- **Semantic model RLS only:** leaves OneLake and SQL access paths open.
- **One report per audience:** duplicates content and does not restrict the underlying data.
- **Load sensitive columns into Gold and hide them with OLS:** more to secure and test, for
  data no report uses yet.

## Consequences

- Each environment is one workspace ([0009](0009-environments-and-promotion.md)), so workspace
  roles cannot separate layers.
- Test identities with consumer-only access must exist in QA.
- Who maintains `DimUserAccess` is not decided.
- Purview integration is still to be evaluated.
