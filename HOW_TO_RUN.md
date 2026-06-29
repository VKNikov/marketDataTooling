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