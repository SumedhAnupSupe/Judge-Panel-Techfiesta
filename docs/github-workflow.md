# GitHub workflow and branch protection

## Branch model

- `main`: stable/release branch.
- `develop`: integration branch for completed feature work.
- Short-lived branches are created from `develop`: `feature/*`, `fix/*`, `chore/*`, `docs/*`.

The initial scaffold PR is intentionally bootstrapped into `main`, because the repository previously had no CI workflows in its base branch. After it is merged, fast-forward `develop` to the updated `main`:

```bash
git fetch origin
git switch develop
git pull origin develop
git merge --ff-only origin/main
git push origin develop
```

If Git reports that a fast-forward is not possible, stop and inspect the branch history rather than force-pushing.

## Branch protection setup

After the scaffold is merged and the GitHub Actions checks have run at least once:

1. Open repository **Settings → Rules → Rulesets** (or **Branches → Branch protection rules**, depending on the GitHub UI).
2. Create a ruleset targeting the `main` branch.
3. Require a pull request before merging.
4. Require at least one approval.
5. Require all conversations to be resolved.
6. Require status checks to pass. Select the check names shown by the first successful Actions run:
   - Backend CI
   - Frontend CI
   - Docker Compose Smoke Test
7. Require the branch to be up to date before merging.
8. Block force pushes and branch deletion.
9. Repeat for `develop`. One approval is recommended there too.

Do not guess the exact status-check context strings before Actions has published them; select the checks from GitHub's available list.

## Pull request path

```text
feature branch -> PR -> develop -> integration testing
develop -> PR -> main -> stable release
```

Never merge an unreviewed feature directly into `main`.
