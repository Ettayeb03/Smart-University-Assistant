$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Push-Location $ProjectRoot

$script:Passed = 0
$script:Failed = 0

function Invoke-Check {
    param(
        [string]$Name,
        [scriptblock]$Action
    )

    try {
        $detail = & $Action
        Write-Host "[OK] $Name" -ForegroundColor Green

        if ($null -ne $detail -and "$detail" -ne "") {
            Write-Host "     $detail"
        }

        $script:Passed++
    }
    catch {
        Write-Host "[FAIL] $Name" -ForegroundColor Red
        Write-Host ("       " + $_.Exception.Message) -ForegroundColor DarkRed
        $script:Failed++
    }
}

Write-Host "`n===== VALIDATION DOCKER EMSI =====" -ForegroundColor Cyan

Invoke-Check "Configuration Docker Compose" {
    $output = & docker compose config --quiet 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }
    "Configuration valide"
}

$containers = @(
    @{ Name = "PostgreSQL"; Container = "emsi-postgres" },
    @{ Name = "Ollama"; Container = "emsi-ollama" },
    @{ Name = "Backend"; Container = "emsi-backend" },
    @{ Name = "Frontend"; Container = "emsi-frontend" },
    @{ Name = "MLflow"; Container = "emsi-mlflow" }
)

foreach ($item in $containers) {
    $containerName = $item.Container
    $serviceName = $item.Name

    Invoke-Check "Health check $serviceName" {
        $state = & docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}no-healthcheck{{end}}' $containerName 2>&1

        if ($LASTEXITCODE -ne 0) {
            throw ($state -join "`n")
        }

        $status = ($state -join "").Trim()

        if ($status -ne "healthy") {
            throw "État détecté : $status"
        }

        "healthy"
    }
}



Invoke-Check "Endpoint Backend" {
    $response = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 10

    if ($response.status -ne "healthy") {
        throw "Le backend ne retourne pas healthy."
    }

    $response.service
}

Invoke-Check "Health Frontend" {
    $response = Invoke-WebRequest -Uri "http://localhost:8501/_stcore/health" -UseBasicParsing -TimeoutSec 10

    if ($response.StatusCode -ne 200) {
        throw "HTTP $($response.StatusCode)"
    }

    "HTTP 200"
}

Invoke-Check "Health MLflow" {
    $response = Invoke-WebRequest -Uri "http://localhost:5000/" -UseBasicParsing -TimeoutSec 10

    if ($response.StatusCode -ne 200) {
        throw "HTTP $($response.StatusCode)"
    }

    "HTTP 200"
}

Invoke-Check "PostgreSQL" {
    $output = & docker compose exec -T db pg_isready -h 127.0.0.1 -p 5432 2>&1

    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }

    ($output -join " ").Trim()
}

Invoke-Check "Modèle Qwen 2.5:3b" {
    $response = Invoke-RestMethod -Uri "http://localhost:11434/api/tags" -TimeoutSec 15
    $models = @($response.models | ForEach-Object { $_.name })

    if ($models -notcontains "qwen2.5:3b") {
        throw "Modèle qwen2.5:3b absent."
    }

    "Modèle disponible"
}

Invoke-Check "Communication Frontend vers Backend" {
    $output = & docker compose exec -T frontend python -c "import urllib.request; print(urllib.request.urlopen('http://backend:8000/health',timeout=5).read().decode())" 2>&1

    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }

    ($output -join " ").Trim()
}

Invoke-Check "Communication Backend vers Ollama" {
    $output = & docker compose exec -T backend python -c "import urllib.request,json; d=json.load(urllib.request.urlopen('http://ollama:11434/api/tags',timeout=10)); print(','.join(x['name'] for x in d.get('models',[])))" 2>&1

    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }

    $modelList = ($output -join " ").Trim()

    if ($modelList -notmatch "qwen2\.5:3b") {
        throw "Qwen non détecté depuis le backend."
    }

    $modelList
}

Invoke-Check "Langues OCR Tesseract" {
    $output = & docker compose exec -T backend tesseract --list-langs 2>&1

    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }

    $languages = $output -join "`n"

    foreach ($language in @("ara", "eng", "fra", "osd")) {
        if ($languages -notmatch "(?m)^\s*$language\s*$") {
            throw "Langue OCR manquante : $language"
        }
    }

    "ara, eng, fra, osd"
}

Invoke-Check "Collection ChromaDB" {
    $output = & docker compose exec -T -e PYTHONPATH=/app backend python -c "import chromadb; c=chromadb.PersistentClient(path='/app/storage/rag/chroma'); print(c.get_collection('emsi_documents').count())" 2>&1

    if ($LASTEXITCODE -ne 0) {
        throw ($output -join "`n")
    }

    $countText = ($output | Select-Object -Last 1).ToString().Trim()
    $count = 0

    if (-not [int]::TryParse($countText, [ref]$count)) {
        throw "Impossible de lire le nombre de chunks : $countText"
    }

    if ($count -lt 1) {
        throw "La collection ChromaDB est vide."
    }

    "$count chunks indexés"
}

Write-Host "`n========== BILAN ==========" -ForegroundColor Cyan
Write-Host "Tests réussis : $script:Passed" -ForegroundColor Green
Write-Host "Tests échoués : $script:Failed" -ForegroundColor Red

Pop-Location

if ($script:Failed -gt 0) {
    exit 1
}

Write-Host "`nValidation Docker terminée avec succès." -ForegroundColor Green
exit 0