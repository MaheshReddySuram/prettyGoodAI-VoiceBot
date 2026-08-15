$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$Python = ".\.venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Project virtual environment not found. Run .\setup.ps1 first."
}

& $Python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "pytest failed." }
& $Python -m compileall -q src tests
if ($LASTEXITCODE -ne 0) { throw "compileall failed." }

& $Python -c @"
from athena_voice_bot.config import Settings

s = Settings.from_env()
fields = [
    ("OPENAI_API_KEY", s.openai_api_key),
    ("TWILIO_ACCOUNT_SID", s.twilio_account_sid),
    ("TWILIO_AUTH_TOKEN", s.twilio_auth_token),
    ("TWILIO_FROM_NUMBER", s.twilio_from_number),
    ("PUBLIC_BASE_URL", s.public_base_url),
    ("WS_BASE_URL", s.ws_base_url),
    ("TARGET_PHONE_NUMBER", s.target_phone_number),
]
missing = [name for name, value in fields if not value]
for name, value in fields:
    print(f"{name}={'set' if value else 'MISSING'}")
s.assert_test_number_only()
print("TARGET_NUMBER_GUARD=ok")
if missing:
    raise SystemExit("Missing required value(s): " + ", ".join(missing))
"@
if ($LASTEXITCODE -ne 0) { throw "Environment readiness check failed." }

Write-Host ""
Write-Host "Ready checks passed."
