# Android-версия (Kivy + Buildozer)

Собирается **только на Linux** (Windows не поддерживается для `buildozer`).
Локально на этой машине только Android SDK + JDK 21.0.8 (без Linux) —
поэтому APK собирается в облаке через GitHub Actions (см. ниже).

## Сборка через GitHub Actions (рекомендуется)

Workflow уже лежит в `.github/workflows/android.yml` в корне репозитория,
проект инициализирован (`git init`, коммит `83c4d50`).

1. Создайте пустой репозиторий на GitHub (без README).
2. Привяжите remote и запушьте:

```powershell
cd C:\Users\RuggedEX\Desktop\Cripto
git remote add origin https://github.com/<ваш_логин>/<репо>.git
git push -u origin main
```

3. Откройте вкладку **Actions** → **Build Android APK** → **Run workflow**
   (или просто запуште — сработает триггер `push` по файлам `android/**`).
4. После сборки скачайте артефакт **cipherapp-apk** (`*.apk`) из завершённого запуска.

## Быстрый запуск UI на Windows (без APK)

```powershell
cd C:\Users\RuggedEX\Desktop\Cripto\android
pip install kivy==2.3.0
python main.py
```

> На Python 3.14 Kivy может не ставиться — используйте Python 3.11/3.12.

## Сборка APK в WSL2

```bash
sudo apt update
sudo apt install -y python3-pip python3-venv openjdk-17-jdk \
  build-essential libssl-dev libffi-dev python3-dev \
  libsdl2-dev libsdl2-image-dev libsdl2-mixer-dev libsdl2-ttf-dev \
  libportmidi-dev libswscale-dev libavformat-dev libavcodec-dev zlib1g-dev \
  libncurses5-dev libncursesw5-dev libsqlite3-dev libgdbm-dev \
  libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev libjpeg-dev curl zip unzip
pip3 install --user buildozer cython==0.29.33
cd /mnt/c/Users/RuggedEX/Desktop/Cripto/android
buildozer -v android debug
# APK: bin/cipherapp-1.0-arm64-v8a-debug.apk
```

## GitHub Actions (без локального Linux)

Создайте `.github/workflows/android.yml` с `buildozer-action` —
APK соберётся в облаке, скачивается из артефактов запуска.

## Структура

- `main.py` — мобильный UI Kivy (вкладки «Таблица»/«Алгоритмы»)
- `cipher_core.py` — копия ядра (синхронизировать с `../cipher_core.py`)
- `buildozer.spec` — конфигурация сборки
- `requirements.txt` — зависимости

## Особенности мобильной версии

- Вкладки вместо боковой панели; таблица — список строк с полями ввода.
- Файлы: `default_table.json` в папке данных приложения (автосохранение при закрытии).
- Экспорт/импорт ключа — через текстовое поле и буфер обмена (без файловых диалогов).
