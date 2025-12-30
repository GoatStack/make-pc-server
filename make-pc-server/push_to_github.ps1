# GitHub에 푸시하는 스크립트

Write-Host "=== GitHub 푸시 스크립트 ===" -ForegroundColor Green
Write-Host ""

# Personal Access Token 입력 받기
$token = Read-Host "Personal Access Token을 입력하세요" -AsSecureString
$tokenPlain = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($token)
)

if ([string]::IsNullOrWhiteSpace($tokenPlain)) {
    Write-Host "토큰이 입력되지 않았습니다." -ForegroundColor Red
    Write-Host ""
    Write-Host "토큰 생성 방법:" -ForegroundColor Yellow
    Write-Host "1. https://github.com/settings/tokens 접속" -ForegroundColor White
    Write-Host "2. 'Generate new token (classic)' 클릭" -ForegroundColor White
    Write-Host "3. 'repo' 체크박스 선택" -ForegroundColor White
    Write-Host "4. 'Generate token' 클릭" -ForegroundColor White
    Write-Host "5. 토큰 복사" -ForegroundColor White
    exit 1
}

# 원격 저장소 URL에 토큰 포함
$remoteUrl = "https://$tokenPlain@github.com/GoatStack/make-pc-server.git"
git remote set-url origin $remoteUrl

Write-Host ""
Write-Host "GitHub에 푸시 중..." -ForegroundColor Cyan
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✅ 성공! GitHub에 업로드되었습니다." -ForegroundColor Green
    Write-Host ""
    Write-Host "GCP 서버에서 클론:" -ForegroundColor Yellow
    Write-Host "cd /opt" -ForegroundColor White
    Write-Host "sudo git clone https://github.com/GoatStack/make-pc-server.git makepc-server" -ForegroundColor White
} else {
    Write-Host ""
    Write-Host "❌ 푸시 실패. 토큰을 확인하세요." -ForegroundColor Red
}

