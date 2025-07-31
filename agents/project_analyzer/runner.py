# Файл: project_analyzer/runner.py
# 📌 Назначение: Точка запуска для анализа проекта с использованием analyzer.py
# 🔄 Используется в: CLI, UI, задачах анализа
# 🧠 Внутри: инициализация анализатора, запуск анализа, вывод результатов
#
# 📥 Входные параметры:
#   - путь к проекту, конфигурация из config.py
# 📤 Выходные данные:
#   - консольный вывод результатов анализа
#
# 🧪 Пример вызова:
#     python -m project_analyzer.runner path/to/project

import sys
from pathlib import Path
from project_analyzer.analyzer import ProjectAnalyzer
from project_analyzer.config import load_config

def main():
    if len(sys.argv) < 2:
        print("Usage: python -m project_analyzer.runner <project_path>")
        sys.exit(1)

    project_path = Path(sys.argv[1])
    if not project_path.exists():
        print(f"Path does not exist: {project_path}")
        sys.exit(1)

    config = load_config()
    analyzer = ProjectAnalyzer(config=config)
    result = analyzer.analyze(project_path)
    print("\n=== Analysis Result ===")
    print(result)

if __name__ == "__main__":
    main()
