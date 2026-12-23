# Day 20 – Version Control with Git (Sets 1, 2, and 3)

Run [run_git_workflows.ps1](run_git_workflows.ps1) in PowerShell to reproduce all three Git repositories, branches, 3-file merge conflicts, stash/hotfix, reflog recovery, rebase/merge, tag/revert, and automated `git bisect` locally.

---

## Set 1 – Payments Service Repository

### Commands Used & Purpose
- `git init -b main` / `git config user.name` / `user.email`: Initialise repository on `main` and set commit author identity.
- `.gitignore` + 5 atomic commits: Excludes `__pycache__/`, `*.pyc`, `.venv/`, `.env`; separates `.gitignore`, validator, processor, config, and tests.
- `git checkout -b feature/refund-validation`: Isolates the refund-validation story for peer review via PR.
- 3-file merge conflict (`validator.py`, `processor.py`, `config.py`): Resolved by unifying bounds (`1 <= amount <= 50000`), standardising processor output, and keeping `MAX_RETRY = 5`.
- `git stash push` -> `hotfix/null-check` -> `git stash pop`: Preserves unfinished work cleanly while shipping an urgent hotfix.
- `git reflog` + `git reset --hard <sha>`: Recovers a commit accidentally dropped by `git reset --hard HEAD~1`.

### Peer PR Review Comments (`feature/refund-validation`, 5+ comments)
1. **Naming**: Rename `max_amt` to `max_refundable_amount` for clarity.
2. **Logic**: Guard against `NaN` or `Decimal`/float precision issues when comparing currency amounts.
3. **Error Handling**: Raise `ValueError` with a clear message on negative `amount` instead of silently returning `False` in all cases.
4. **Tests**: Add boundary unit tests for `amount == 0`, `amount == max_amt`, and `amount > max_amt`.
5. **Readability**: Add a concise docstring explaining inclusive upper bound semantics.

---

## Set 2 – Healthcare Reporting Repository

### History Difference: Rebase + Fast-Forward vs Merge Commit
- **Fast-forward (`--ff-only` after `git rebase develop`)**: Moves the branch pointer forward linearly with no extra merge commit—clean, bisect-friendly history.
- **Merge commit (`--no-ff`)**: Preserves an explicit merge node (`Merge PR ...`) showing when a feature or release batch landed on `main`/`develop`.

### 3-File Conflict Resolution Decisions
1. `validator/schema.py`: Kept both required discharge fields (`admission_date`, `discharge_date`) rather than picking one side.
2. `report_formatter.py`: Retained the stricter ISO-8601 date format from `develop` for regulatory consistency.
3. `config.py`: Merged both audit and export flags (`AUDIT_ENABLED = True`, `EXPORT_CSV = True`).

### Tagging & `git revert` vs `git reset`
- Tagged release with annotated tag: `git tag -a v1.0.0 -m "Release v1.0.0"`.
- Used `git revert HEAD` on the shared branch instead of `git reset`: `revert` creates a new compensating commit without rewriting shared history, avoiding force-push conflicts for teammates.

### Branching Strategy Recommendation: **GitFlow**
For a healthcare analytics team where **release stability matters more than speed**:
1. Dedicated `release/*` and `develop` branches isolate QA/compliance sign-off from ongoing feature work.
2. `main` always mirrors production releases (`v1.0.0` tags) for auditable healthcare reporting.
3. `hotfix/*` branches allow emergency patches to `main` without pulling unverified `develop` features.

---

## Set 3 – Retail Pricing Engine Repository

### Fork & Upstream Sync
```powershell
git remote add upstream <original-repo-url>
git fetch upstream
git checkout main
git merge upstream/main
```

### Code-Review Checklist (`feature/festive-discount`)
- **Correctness**: [PASS] Discount rate applied once; no negative final prices.
- **Tests**: [PASS] Boundary tests for `0%`, `50%` cap, and invalid inputs included.
- **Security**: [PASS] No hardcoded secrets or unsafe `eval`/SQL string interpolation.
- **Readability**: [PASS] Clear function names, type hints, and docstrings.

### Stash, Cherry-Pick, and `git bisect`
- `git bisect start HEAD HEAD~3` with automated `git bisect run` binary-searched the commit history and pinpointed the exact commit introducing the 50% pricing bug (`feat: festive discount (buggy 50%)`).
- `git cherry-pick <fix-sha>` ports the targeted fix commit onto the release branch without merging unrelated changes.

### Branching Strategy Recommendation: **Trunk-Based Development**
For a retail team shipping **weekly price-rule changes** with `main` always deployable:
1. Short-lived feature branches (< 1–2 days) + feature flags keep `main` continuously releasable.
2. Eliminates long-lived branch merge conflicts across pricing files.
3. Enables rapid weekly CI/CD releases and fast `git bisect` / rollback when a pricing rule misbehaves.
