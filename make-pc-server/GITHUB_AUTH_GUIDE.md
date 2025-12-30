# GitHub 인증 가이드 (Windows)

## Personal Access Token 생성 방법

### 1단계: GitHub에서 토큰 생성

1. GitHub 로그인
2. 우측 상단 프로필 클릭 → **Settings**
3. 좌측 메뉴에서 **Developer settings** 클릭
4. **Personal access tokens** → **Tokens (classic)** 클릭
5. **Generate new token (classic)** 클릭
6. 설정:
   - **Note**: "Make-PC Server" (설명)
   - **Expiration**: 원하는 기간 선택 (90일 또는 No expiration)
   - **Select scopes**: `repo` 체크박스 선택
7. **Generate token** 클릭
8. **토큰 복사** (한 번만 보여줌!)

### 2단계: 토큰으로 푸시

PowerShell에서:

```powershell
# 원격 저장소 URL을 토큰 포함 URL로 변경
git remote set-url origin https://토큰@github.com/GoatStack/make-pc-server.git

# 또는 사용자명과 토큰 사용
git remote set-url origin https://사용자명:토큰@github.com/GoatStack/make-pc-server.git

# 푸시 (비밀번호 입력 시 토큰 입력)
git push -u origin main
```

### 방법 2: Git Credential Manager 사용 (더 안전)

```powershell
# 푸시 시도
git push -u origin main

# 사용자명 입력: GitHub 사용자명
# 비밀번호 입력: Personal Access Token (토큰)
```

### 방법 3: SSH 사용 (권장)

```powershell
# SSH 키 생성 (이미 있으면 생략)
ssh-keygen -t ed25519 -C "your_email@example.com"
# Enter 키 여러 번 눌러서 기본값 사용

# 공개 키 확인
cat ~/.ssh/id_ed25519.pub

# GitHub → Settings → SSH and GPG keys → New SSH key
# 위에서 복사한 키 추가

# 원격 저장소를 SSH URL로 변경
git remote set-url origin git@github.com:GoatStack/make-pc-server.git

# 푸시
git push -u origin main
```

## 빠른 해결 방법

가장 빠른 방법은 Personal Access Token을 생성한 후:

```powershell
git push -u origin main
```

사용자명: `GoatStack` (또는 본인 GitHub 사용자명)
비밀번호: Personal Access Token (토큰)

