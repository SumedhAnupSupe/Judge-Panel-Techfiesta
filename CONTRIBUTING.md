# Contributor Guide

Welcome to the TechFiesta 27 Judge Scoring & Evaluation project.

This guide explains the basic workflow for contributing. We use GitHub Issues to track work and pull requests (PRs) to review and merge code.

## 1. Pick an issue

1. Open the repository's **Issues** tab.
2. Choose an issue that is not already being worked on.
3. Read its scope, acceptance criteria, and dependencies.
4. Ask in the issue before starting if anything is unclear.
5. Coordinate with the team so two people do not implement the same feature.

For backend work, issues are identified as `BE-01`, `BE-02`, and so on. Do not start an issue while its dependencies are still incomplete.

## 2. Set up the project

Clone the repository once:

```bash
git clone https://github.com/SumedhAnupSupe/Judge-Panel-Techfiesta.git
cd Judge-Panel-Techfiesta
```

Create your local environment file and start the stack:

```bash
cp .env.example .env
docker compose up --build
```

Keep Docker running while you work. The development services are:

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- API documentation: http://localhost:8000/docs
- PostgreSQL: localhost:5432

Use the setup instructions in the README and `docs/development.md` if you run into problems.

## 3. Create a branch

Always start from the latest `develop` branch:

```bash
git switch develop
git pull origin develop
git switch -c feature/BE-XX-short-description
```

Replace `BE-XX` with the issue number. Examples:

- `feature/BE-01-domain-model`
- `fix/BE-12-score-validation`
- `docs/contributor-guide`

Use `fix/` for bug fixes, `chore/` for maintenance, and `docs/` for documentation.

**Never commit directly to `main` or `develop`.**

## 4. Make your changes

- Keep each branch focused on one issue or a small, closely related set of changes.
- Follow the existing folder structure and coding style.
- Keep API route handlers thin; put business logic in services.
- Validate request data on the backend. Never trust totals, permissions, or ownership checks sent by the frontend.
- Use Alembic migrations for database schema changes.
- Add or update tests whenever behaviour changes.
- Update documentation when setup, API behaviour, or data contracts change.
- Do not commit `.env`, passwords, tokens, real judge credentials, or local database files.

If your work depends on another issue, coordinate with the person handling it rather than duplicating their changes.

## 5. Run checks before pushing

For backend changes, run:

```bash
docker compose exec backend ruff check .
docker compose exec backend pytest -q
```

For frontend changes, run:

```bash
docker compose exec frontend npm run typecheck
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

Also check that the application starts correctly:

```bash
docker compose up --build
```

Run the checks relevant to your changes. GitHub Actions will run the repository checks again when you open a PR.

## 6. Commit and push

Make small, meaningful commits:

```bash
git status
git add <files-you-changed>
git commit -m "feat: implement evaluation draft saving"
git push -u origin HEAD
```

Do not use `git add .` blindly. Check `git status` first so you do not accidentally commit secrets, generated files, or unrelated changes.

## 7. Open a pull request

1. Open GitHub and create a PR from your branch **into `develop`**.
2. Link the issue in the PR description (for example, `Closes #12`).
3. Explain what changed and any important implementation decisions.
4. List the tests/checks you ran and their results.
5. Add screenshots only when the change affects the UI.
6. Request a review from another team member.

Do not merge your own PR without the team's review. Wait for the required CI checks to pass and address review comments. Resolve conversations after making the requested changes.

## 8. After the PR is merged

Update your local `develop` branch before starting the next issue:

```bash
git switch develop
git pull origin develop
git branch -d <your-branch-name>
```

If you have uncommitted work, save it before switching branches. Do not force-push or rewrite shared branch history.

## Pull request checklist

Before requesting review, confirm:

- [ ] The PR targets `develop`.
- [ ] The related issue is linked.
- [ ] The change is limited to the stated scope.
- [ ] Relevant tests and checks pass.
- [ ] Database changes include an Alembic migration.
- [ ] Documentation is updated where needed.
- [ ] No secrets, credentials, or local data are included.
- [ ] The PR description explains the change and testing performed.

When in doubt, ask in the relevant GitHub issue before making a large or breaking change.
