# GitHub에 업로드하기

## 1단계: GitHub 저장소 생성

1. [GitHub](https://github.com)에 로그인
2. 우측 상단 **+** 버튼 클릭 → **New repository**
3. 저장소 설정:
   - **Repository name**: `makepc-server` (또는 원하는 이름)
   - **Description**: "Make-PC Server Application"
   - **Public** 또는 **Private** 선택
   - **Initialize this repository with** 체크박스는 모두 해제
4. **Create repository** 클릭

## 2단계: 로컬 저장소와 GitHub 연결

PowerShell에서 다음 명령어 실행:

```powershell
# GitHub 저장소 URL로 변경 (아래 예시는 본인의 저장소 URL로 변경)
git remote add origin https://github.com/사용자명/저장소명.git

# 예시
git remote add origin https://github.com/yourusername/makepc-server.git
```

## 3단계: GitHub에 푸시

```powershell
# 메인 브랜치를 main으로 변경 (GitHub 기본값)
git branch -M main

# GitHub에 푸시
git push -u origin main
```

## 인증 방법

### 방법 1: Personal Access Token (권장)

1. GitHub → Settings → Developer settings → Personal access tokens → Tokens (classic)
2. **Generate new token (classic)** 클릭
3. 권한 선택: `repo` 체크
4. 토큰 생성 후 복사
5. 푸시 시 비밀번호 대신 토큰 입력

### 방법 2: SSH 키 사용

```powershell
# SSH 키 생성 (이미 있으면 생략)
ssh-keygen -t ed25519 -C "your_email@example.com"

# 공개 키 복사
cat ~/.ssh/id_ed25519.pub

# GitHub → Settings → SSH and GPG keys → New SSH key
# 위에서 복사한 키 추가

# 원격 저장소를 SSH URL로 변경
git remote set-url origin git@github.com:사용자명/저장소명.git
```

## 완료!

이제 GitHub에서 코드를 확인할 수 있습니다.

## GCP 서버에서 클론하기

```bash
cd /opt
sudo git clone https://github.com/사용자명/저장소명.git makepc-server
sudo chown -R $USER:$USER makepc-server
cd makepc-server
./install.sh
```

