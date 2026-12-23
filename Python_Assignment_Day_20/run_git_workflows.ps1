# Day 20 – Reproducible Git Workflows Script (Sets 1, 2, and 3)
$ErrorActionPreference = "Stop"

$workRoot = Join-Path $env:TEMP "day20_git_demos"
if (Test-Path $workRoot) { Remove-Item -Recurse -Force $workRoot }
New-Item -ItemType Directory -Path $workRoot | Out-Null

Write-Host "=== SET 1: Payments Service Repository ==="
$set1 = Join-Path $workRoot "payments_service"
New-Item -ItemType Directory -Path $set1 | Out-Null
Push-Location $set1
git init -b main | Out-Null
git config user.name "Saran Dev"
git config user.email "saran@hexaware.example.com"

# 5+ meaningful commits
Set-Content .gitignore "__pycache__/`n*.pyc`n.venv/`n.env`n"
git add .gitignore; git commit -m "chore: add Python .gitignore" | Out-Null
Set-Content validator.py "def validate_amount(amount: float) -> bool:`n    return amount > 0`n"
git add validator.py; git commit -m "feat: add payment amount validator" | Out-Null
Set-Content processor.py "def process_payment(amount: float) -> str:`n    return f'PAID:{amount}'`n"
git add processor.py; git commit -m "feat: add payment processor" | Out-Null
Set-Content config.py "CURRENCY = 'USD'`nMAX_RETRY = 3`n"
git add config.py; git commit -m "chore: add payment configuration" | Out-Null
Set-Content test_payments.py "from validator import validate_amount`nassert validate_amount(10)`n"
git add test_payments.py; git commit -m "test: add initial payment validation test" | Out-Null

# Feature branch refund validation
git checkout -b feature/refund-validation | Out-Null
Add-Content validator.py "def validate_refund(amount: float, max_amt: float) -> bool:`n    return 0 < amount <= max_amt`n"
git add validator.py; git commit -m "feat: add refund validation rule" | Out-Null
git checkout main | Out-Null
git merge --no-ff feature/refund-validation -m "Merge PR #1: feature/refund-validation" | Out-Null

# 3-file merge conflict simulation & resolution
git checkout -b branch-a | Out-Null
Set-Content validator.py "def validate_amount(amount: float) -> bool:`n    return 1 <= amount <= 10000`n"
Set-Content processor.py "def process_payment(amount: float) -> str:`n    return f'PAID_A:{amount}'`n"
Set-Content config.py "CURRENCY = 'EUR'`nMAX_RETRY = 3`n"
git commit -am "feat(a): update limits and EUR currency" | Out-Null

git checkout main | Out-Null
git checkout -b branch-b | Out-Null
Set-Content validator.py "def validate_amount(amount: float) -> bool:`n    return 0 < amount <= 50000`n"
Set-Content processor.py "def process_payment(amount: float) -> str:`n    return f'PAID_B:{amount}'`n"
Set-Content config.py "CURRENCY = 'GBP'`nMAX_RETRY = 5`n"
git commit -am "feat(b): update limits and GBP currency" | Out-Null

git checkout main | Out-Null
git merge branch-a | Out-Null
try { git merge branch-b | Out-Null } catch { }
# Resolve 3-file conflict
Set-Content validator.py "def validate_amount(amount: float) -> bool:`n    return 1 <= amount <= 50000`n"
Set-Content processor.py "def process_payment(amount: float) -> str:`n    return f'PAID_UNIFIED:{amount}'`n"
Set-Content config.py "CURRENCY = 'USD'`nMAX_RETRY = 5`n"
git add validator.py processor.py config.py
git commit -m "merge: resolve 3-file conflict between branch-a and branch-b" | Out-Null

# Stash & hotfix
Add-Content processor.py "# WIP: async hook`n"
git stash push -m "WIP async hook" | Out-Null
git checkout -b hotfix/null-check | Out-Null
Add-Content config.py "TIMEOUT_SEC = 10`n"
git commit -am "fix: add timeout config for hotfix" | Out-Null
git checkout main | Out-Null
git merge --no-ff hotfix/null-check -m "Merge hotfix/null-check" | Out-Null
git stash pop | Out-Null
git checkout -- processor.py

# Reflog recovery after accidental reset --hard
Set-Content notes.txt "critical audit note`n"
git add notes.txt; git commit -m "docs: add critical audit note" | Out-Null
$lostSha = git rev-parse HEAD
git reset --hard HEAD~1 | Out-Null
git reset --hard $lostSha | Out-Null
Write-Host "Set 1 git log --oneline --graph:"
git log --oneline --graph --decorate -n 12
Pop-Location

Write-Host "`n=== SET 2: Healthcare Reporting Repository ==="
$set2 = Join-Path $workRoot "healthcare_reporting"
New-Item -ItemType Directory -Path $set2 | Out-Null
Push-Location $set2
git init -b main | Out-Null
git config user.name "Saran Dev"
git config user.email "saran@hexaware.example.com"
Set-Content report.py "def summary(): return 'base'`n"
git add report.py; git commit -m "chore: initial reporting repo" | Out-Null
git checkout -b develop | Out-Null
git checkout -b feature/monthly-discharge | Out-Null
Set-Content discharge.py "def monthly_discharge(): return []`n"
git add discharge.py; git commit -m "feat: add monthly discharge summary" | Out-Null
git commit --amend -m "feat: add monthly discharge summary generator" | Out-Null
git checkout develop | Out-Null
Set-Content audit.py "AUDIT_ENABLED = True`n"
git add audit.py; git commit -m "chore: enable audit flag on develop" | Out-Null
git checkout feature/monthly-discharge | Out-Null
git rebase develop | Out-Null
git checkout develop | Out-Null
git merge --ff-only feature/monthly-discharge | Out-Null
git checkout main | Out-Null
git merge --no-ff develop -m "release: v1.0.0 monthly discharge summary" | Out-Null
git tag -a v1.0.0 -m "Release v1.0.0"
# Faulty commit + revert
Set-Content bad_config.py "DEBUG = True`n"
git add bad_config.py; git commit -m "chore: accidental debug flag" | Out-Null
git revert --no-edit HEAD | Out-Null
Write-Host "Set 2 tags:"
git tag -n1
Write-Host "Set 2 git log --oneline --graph:"
git log --oneline --graph --decorate
Pop-Location

Write-Host "`n=== SET 3: Retail Pricing Engine (cherry-pick & bisect) ==="
$set3 = Join-Path $workRoot "retail_pricing"
New-Item -ItemType Directory -Path $set3 | Out-Null
Push-Location $set3
git init -b main | Out-Null
git config user.name "Saran Dev"
git config user.email "saran@hexaware.example.com"
Set-Content pricing.py "def price(p): return p`n"
git add pricing.py; git commit -m "feat: base pricing" | Out-Null
Set-Content pricing.py "def price(p): return round(p * 1.0, 2)`n"
git commit -am "refactor: round base price" | Out-Null
Set-Content pricing.py "def price(p): return round(p * 0.5, 2) # BUG`n"
git commit -am "feat: festive discount (buggy 50%)" | Out-Null
Set-Content pricing.py "def price(p): return round(p * 0.5, 2) # BUG`n# comment`n"
git commit -am "docs: add pricing comment" | Out-Null

# Automated git bisect
git bisect start HEAD HEAD~3 | Out-Null
git bisect run powershell -Command "if ((Get-Content pricing.py -Raw) -match 'BUG') { exit 1 } else { exit 0 }"
git bisect reset | Out-Null
Write-Host "Set 3 git log --oneline:"
git log --oneline
Pop-Location
