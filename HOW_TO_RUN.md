# How to Run — Crypto Risk Dashboard

Ръководство за стартиране, спиране и рестартиране на backend и frontend.

---

## 📋 Prerequisites (изисквания)

Преди всичко, провери дали имаш инсталирано:

```bash
python --version      # Трябва да е 3.10+
node --version        # Трябва да е 18+
npm --version
```

Ако нещо липсва:
- **Python**: https://www.python.org/downloads/
- **Node.js**: https://nodejs.org/

---

## 🐍 Backend (FastAPI)

Backend-ът работи на **порт 8000**.

### Стартиране (за първи път)

```bash
# 1. Отиди в backend директорията
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard\backend

# 2. (Само веднъж) Инсталирай dependencies
pip install -r requirements.txt

# 3. Пусни сървъра
uvicorn main:app --reload --port 8000
```

Сървърът трябва да покаже:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started reloader process
🚀 Starting Crypto Risk Dashboard API...
📊 Registered 8 default assets
INFO:     Application startup complete.
```

### Спиране

В терминала, където работи backend:
```bash
Ctrl + C
```

### Рестартиране

**Ако не си спрял backend-а:**
1. Спри го с `Ctrl + C`
2. Пусни пак: `uvicorn main:app --reload --port 8000`

**Ако си затворил терминала:**
1. Отвори нов терминал
2. Отиди в backend директорията
3. Пусни: `uvicorn main:app --reload --port 8000`

**Ако нещо не работи:**
```bash
# Провери дали порт 8000 е свободен
netstat -ano | findstr :8000

# Ако има процес на порта, kill-ни го:
taskkill /F /PID <PID_от_резултата>

# После пак пусни uvicorn
```

### Проверка дали работи

Отвори в браузър:
```
http://localhost:8000/docs
```
Трябва да видиш **Swagger UI** с всички endpoints.

Или:
```
http://localhost:8000/api/assets
```
Трябва да върне JSON със списък от 8 актива.

---

## ⚛️ Frontend (React + Vite)

Frontend-ът работи на **порт 3000**.

### Стартиране (за първи път)

```bash
# 1. Отвори НОВ терминал (не спирай backend)

# 2. Отиди в frontend директорията
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard\frontend

# 3. (Само веднъж) Инсталирай dependencies
npm install

# 4. Пусни dev сървъра
npm run dev
```

Трябва да видиш:
```
  VITE v5.x.x  ready in xxx ms

  ➜  Local:   http://localhost:3000/
  ➜  Network: use --host to expose
  ➜  press h + enter to show help
```

### Спиране

В терминала, където работи frontend:
```bash
Ctrl + C
```

### Рестартиране

**Ако не си спрял:**
1. `Ctrl + C`
2. `npm run dev`

**Ако си затворил терминала:**
1. Отвори нов терминал
2. Отиди във frontend директорията
3. `npm run dev`

**Ако има проблем с порт 3000:**
```bash
# Провери дали порт 3000 е свободен
netstat -ano | findstr :3000

# Ако има процес:
taskkill /F /PID <PID>
```

### Проверка дали работи

Отвори в браузър:
```
http://localhost:3000
```

Трябва да видиш **Crypto Risk Dashboard**.

---

## 🔄 Стандартен работен процес

### Всеки ден (за работа):

1. **Стартирай backend** (терминал 1):
```bash
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard\backend
uvicorn main:app --reload --port 8000
```

2. **Стартирай frontend** (терминал 2 — отделен):
```bash
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard\frontend
npm run dev
```

3. **Отвори браузъра** на `http://localhost:3000`

4. **Спри ги** когато приключиш:
   - `Ctrl + C` и в двата терминала

---

## 🚨 Troubleshooting

### Backend проблеми

**Грешка при `pip install`:**
```bash
# Виж версията на Python
python --version

# Трябва да е 3.10+
```

**Backend не отговаря:**
```bash
# Провери дали работи
curl http://localhost:8000/

# Провери за грешки в терминала
```

**Порт 8000 зает:**
```bash
# Windows
netstat -ano | findstr :8000
taskkill /F /PID <PID>
```

### Frontend проблеми

**Грешка при `npm install`:**
```bash
# Изтрий node_modules и опитай пак
rm -rf node_modules package-lock.json
npm install
```

**Frontend не зарежда данни:**
```bash
# 1. Провери дали backend работи
curl http://localhost:8000/api/assets

# 2. Провери браузъра:
#    F12 → Network tab → виж дали /api/... заявките минават

# 3. Рестартирай и двата
```

**Порт 3000 зает:**
```bash
netstat -ano | findstr :3000
taskkill /F /PID <PID>
```

### Vite HMR не работи (промени не се виждат)

Понякога Vite hot-reload спира да работи. Решение:

```bash
# Спри frontend
Ctrl + C

# Пусни пак
npm run dev
```

Ако пак не работи — чисти кеша:
```bash
rm -rf node_modules/.vite
npm run dev
```

---

## 📂 Структура на проекта

```
crypto-risk-dashboard/
├── backend/
│   └── ...     # Стартирай: cd backend && uvicorn main:app --reload --port 8000
│
└── frontend/
    └── ...     # Стартирай: cd frontend && npm run dev
```

---

## 📡 Ports

| Service | Port | URL |
|---------|------|-----|
| Backend (FastAPI) | 8000 | http://localhost:8000 |
| Backend Docs | 8000 | http://localhost:8000/docs |
| Frontend (Vite) | 3000 | http://localhost:3000 |

---

## ⌨️ Бързи клавиши

| Действие | Клавиш |
|----------|--------|
| Спиране на сървър | `Ctrl + C` |
| DevTools в браузъра | `F12` |
| Refresh страница | `F5` или `Ctrl + R` |
| Hard refresh | `Ctrl + Shift + R` |

---

## 🧪 Regression Tests (Headless screenshot framework)

Автоматични screenshot/diff проверки на всички 8 таба. Стартира Edge headless, минава през всеки таб и валидира:
- DOM структура (`data-test` селекторите присъстват)
- `bodyLen` допустимо отклонение от baseline (±20%)
- 0 Runtime exceptions / unhandled rejections
- 0 /api/* 4xx/5xx отговори
- (опционално) Pixel diff vs `pixel_baselines/<tab>.png` (default tolerance 2%)

### Изисквания

- Edge browser (`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`)
- Pillow + numpy: `pip install Pillow numpy` (numpy вече е в `requirements.txt`)
- Backend + frontend стартирани (виж по-горе)

### Бърз старт

**С PowerShell wrapper-а:**
```powershell
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard
.\screenshots\run_regression.ps1                 # quick DOM-only run
.\screenshots\run_regression.ps1 -PixelDiff        # full pixel diff
.\screenshots\run_regression.ps1 -Tabs overview,macro  # specific tabs
```

**С cmd wrapper-а:**
```cmd
cd C:\Users\Vassil\.openclaw\workspace\projects\crypto-risk-dashboard
screenshots\regression                          REM quick DOM
screenshots\regression pixel-diff               REM full pixel diff
screenshots\regression update                   REM record bodyLen baselines
screenshots\regression update-pixel             REM record pixel baselines
```

**Директно с Python:**
```powershell
python screenshots\regression_test.py                       # quick DOM run
python screenshots\regression_test.py --pixel-diff         # full pixel diff
python screenshots\regression_test.py --no-screenshots     # DOM-only, fastest
python screenshots\regression_test.py --tabs equity_valuations btc_cycles
python screenshots\regression_test.py --update-baselines
python screenshots\regression_test.py --update-pixel-baselines
python screenshots\regression_test.py --no-screenshots --tabs overview macro
```

### Кога да update-вам baselines

- **След като си сигурен, че новата версия е правилната** (нова секция, нов таб, промяна в layout-а) — `update-pixel-baselines` записва нови PNG-та; `update-baselines` записва нови `bodyLen` стойности.
- **НИКОГА** без да си прегледал визуално screenshot-ите — pixel diff може да скрие реални проблеми.

### Какво се генерира

Всяко стартиране прави `screenshots/regression_runs/<ts>/` с:
- `<tab>.png` — full-page screenshot на таба
- `report.md` — markdown доклад с per-tab резултати
- `summary.json` — machine-readable за CI интеграция
- (при `--pixel-diff` с failure) `<tab>-pixel-diff.png` — red overlay върху разликите

### Изходни кодове

| Код | Значение |
|-----|----------|
| 0   | Всички табове PASS |
| 1   | Поне един таб FAIL (render грешка, missing selector, pixel diff над tolerance, etc.) |
| 2   | Backend не е достъпен или Edge не успя да стартира |

### Архитектура

```
screenshots/
├── cdp_capture.py          # reusable Edge CDP library (Phase A)
├── regression_test.py      # CLI test framework (Phase C+D)
├── regression.cmd          # cmd wrapper
├── run_regression.ps1      # PowerShell wrapper
├── baselines.json          # structural baselines (bodyLen per tab) — TRACKED
├── pixel_baselines/        # PNG screenshots per tab — IGNORED (re-generated)
└── regression_runs/        # per-run output dir — IGNORED
```

### Добавяне на нова проверка

При добавяне на нов таб, добави ред в `TAB_SPECS` в `regression_test.py`:
```python
TabSpec("my_new_tab", "My New Tab",
        expected_data_tests=("tab-my-new-tab", "my-section"),
        min_body_len=8000,
),
```
и обвий root-а на таба с `<div data-test="tab-my-new-tab">` в `App.tsx`.
След това `python screenshots/regression_test.py --update-baselines --update-pixel-baselines`.