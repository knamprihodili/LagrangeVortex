# LagrangeVortex

Симуляция невесомых частиц в гравитационном поле двух тел: плоская круговая ограниченная задача трёх тел во вращающейся системе координат. Python, NumPy, PyQt6 и PyQtGraph.

## Запуск без Python

Готовые сборки для Windows x64 размещаются в разделе **Releases** репозитория.

- `LagrangeVortex-Windows-x64.zip`: полностью распаковать архив и запустить `LagrangeVortex/LagrangeVortex.exe`. Папку `_internal` нужно оставить рядом. Этот вариант быстрее запускается.
- `LagrangeVortex-Windows-x64.exe`: отдельный исполняемый файл. При каждом запуске библиотеки распаковываются во временную папку, поэтому открытие может занять больше времени.

Устанавливать Python или библиотеки для этих сборок не требуется.

## Управление

- Выбор системы и ползунок массы находятся справа.
- Кнопки распределений создают облака около L4/L5, поток около L1 или кольцо.
- ЛКМ на графике добавляет частицы, колесо меняет масштаб.
- F11 переключает полноэкранный режим, Esc выходит из него.
- Панель ошибки интеграла Якоби показывает отклонение от начального значения.

## Запуск исходников

Используется Python 3.15 x64. Команды выполняются в PowerShell из корня проекта.

```powershell
py -3.15 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

## Сборка Windows

Сборка выполняется на Windows x64.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Если окружение создано через uv без pip:

```powershell
uv pip install --python .\.venv\Scripts\python.exe -r requirements-build.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

Результаты находятся в `dist`: ZIP с папкой приложения, самостоятельный EXE и `SHA256SUMS.txt` с контрольными суммами. Внутри сборок сохранены метаданные и лицензии основных зависимостей.

## Проверки

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```