
from pathlib import Path
from datetime import datetime
import shutil
import json
import uuid

import storage


LEGACY_LOG_NAME = "sort_history.json"
TEMP_LOG_NAME = "sort_history.tmp"
CATEGORIES_FILE = Path(__file__).parent / "categories.json"


def load_categories():
    try:
        with open(CATEGORIES_FILE, "r", encoding="utf-8") as file:
            categories = json.load(file)

    except (OSError, json.JSONDecodeError) as error:
        print(f"Не удалось загрузить категории: {error}")
        return None

    if not isinstance(categories, dict):
        print("Ошибка: неправильный формат файла категорий.")
        return None

    for category, extensions in categories.items():
        if not isinstance(category, str) or not category.strip():
            print("Ошибка: обнаружено неправильное название категории.")
            return None

        if not isinstance(extensions, list):
            print(f"Ошибка: список расширений категории {category} повреждён.")
            return None

        for extension in extensions:
            if not isinstance(extension, str) or not extension.startswith("."):
                print(f"Ошибка: неправильное расширение в категории {category}.")
                return None

    if "Other" not in categories:
        print("Ошибка: отсутствует обязательная категория Other.")
        return None

    return categories


def get_category(file, categories):
    extension = file.suffix.lower()

    for category, extensions in categories.items():
        if category == "Other":
            continue

        if extension in extensions:
            return category

    return "Other"


def get_unique_path(path):
    if not path.exists():
        return path

    counter = 1

    while True:
        new_path = path.with_name(
            f"{path.stem}_{counter}{path.suffix}"
        )

        if not new_path.exists():
            return new_path

        counter += 1


def is_internal_file(file):
    if file.name in (LEGACY_LOG_NAME, TEMP_LOG_NAME):
        return True

    if file.name.startswith("sort_history_") and file.suffix.lower() == ".json":
        return True

    return False


def load_history(folder):
    history_path = storage.get_history_path(folder)
    legacy_path = folder / LEGACY_LOG_NAME

    central_history_exists = history_path.exists()
    legacy_history_exists = legacy_path.exists()

    try:
        history = storage.load_history(folder)

    except (OSError, json.JSONDecodeError) as error:
        print(f"Не удалось прочитать журнал: {error}")
        return None

    if not isinstance(history, dict):
        print("Ошибка: неправильный формат журнала.")
        return None

    if "operations" in history and "sessions" not in history:
        operations = history["operations"]

        if not isinstance(operations, list):
            print("Ошибка: повреждён старый журнал.")
            return None

        history = {"sessions": []}

        if operations:
            history["sessions"].append({
                "id": "legacy",
                "created_at": "Дата неизвестна",
                "status": "active",
                "operations": operations,
                "total_operations": len(operations)
            })

        print("Старый формат журнала преобразован.")

    sessions = history.get("sessions")

    if not isinstance(sessions, list):
        print("Ошибка: список сессий отсутствует или повреждён.")
        return None

    changed = False

    for session in sessions:
        if not isinstance(session, dict):
            print("Ошибка: обнаружена повреждённая сессия.")
            return None

        if not isinstance(session.get("operations"), list):
            print("Ошибка: список операций повреждён.")
            return None

        if session.get("status") not in ("active", "undone"):
            print("Ошибка: неизвестный статус сессии.")
            return None

        if "total_operations" not in session:
            session["total_operations"] = len(session["operations"])
            changed = True

        for operation in session["operations"]:
            if not isinstance(operation, dict):
                print("Ошибка: обнаружена повреждённая операция.")
                return None

            if not isinstance(operation.get("original"), str):
                print("Ошибка: отсутствует исходный путь файла.")
                return None

            if not isinstance(operation.get("destination"), str):
                print("Ошибка: отсутствует путь назначения.")
                return None

            if not operation.get("operation_id"):
                operation["operation_id"] = str(uuid.uuid4())
                changed = True

    folder_path = str(Path(folder).resolve())

    if history.get("folder_path") != folder_path:
        history["folder_path"] = folder_path
        changed = True

    if not central_history_exists:
        changed = True

    if changed:
        if not storage.save_history(history, folder):
            print("Не удалось сохранить историю в центральное хранилище.")
            return None

        if legacy_history_exists:
            print("Старая история перенесена в центральное хранилище.")
        else:
            print("История подготовлена в центральном хранилище.")

    if legacy_history_exists:
        if storage.archive_legacy_history(folder):
            print("Старый журнал убран из сортируемой папки.")
        else:
            print("ВНИМАНИЕ: старый журнал остался в исходной папке.")

    return history


def save_history(history, folder):
    return storage.save_history(history, folder)


def format_session_date(date_string):
    try:
        date = datetime.fromisoformat(date_string)
        return date.strftime("%d.%m.%Y %H:%M")

    except (ValueError, TypeError):
        return date_string


def undo_session(folder, session_index):
    history = load_history(folder)

    if history is None:
        print("Отмена невозможна: журнал недоступен.")
        return

    sessions = history["sessions"]

    if session_index < 0 or session_index >= len(sessions):
        print("Ошибка: такая сортировка не существует.")
        return

    session = sessions[session_index]

    if session["status"] == "undone":
        print("Эта сортировка уже полностью отменена.")
        return

    operations = session["operations"]

    if not operations:
        session["status"] = "undone"
        save_history(history, folder)
        print("В этой сортировке нет операций для отмены.")
        return

    print("\nОТМЕНА ВЫБРАННОЙ СОРТИРОВКИ")
    print("=" * 50)

    restored_count = 0
    remaining_operations = []

    for operation in reversed(operations):
        source = Path(operation["destination"])
        destination = Path(operation["original"])

        if not source.exists():
            print(f"Файл не найден: {source}")
            remaining_operations.append(operation)
            continue

        if destination.exists():
            print(f"Нельзя восстановить: {destination}")
            print("Файл с таким именем уже существует.")
            remaining_operations.append(operation)
            continue

        try:
            shutil.move(str(source), str(destination))
            print(f"Восстановлен: {destination.name}")
            restored_count += 1

        except OSError as error:
            print(f"Ошибка восстановления: {error}")
            remaining_operations.append(operation)

    session["operations"] = list(reversed(remaining_operations))

    if not session["operations"]:
        session["status"] = "undone"
        print("\nСортировка полностью отменена.")
    else:
        print("\nНекоторые операции остались в журнале.")
        print("Их можно будет попробовать отменить повторно.")

    if save_history(history, folder):
        print("Журнал обновлён.")
    else:
        print("ВНИМАНИЕ: не удалось обновить журнал.")

    print(f"\nВосстановлено файлов: {restored_count}")


def view_session_details(folder, session_index):
    history = load_history(folder)

    if history is None:
        print("Не удалось открыть историю.")
        return

    sessions = history["sessions"]

    if session_index < 0 or session_index >= len(sessions):
        print("Ошибка: такой сортировки не существует.")
        return

    session = sessions[session_index]
    operations = session["operations"]

    created_at = format_session_date(
        session.get("created_at", "Дата неизвестна")
    )

    total_operations = session.get(
        "total_operations",
        len(operations)
    )

    remaining_operations = len(operations)
    restored_operations = max(
        0,
        total_operations - remaining_operations
    )

    status = (
        "Активна"
        if session["status"] == "active"
        else "Отменена"
    )

    print("\nПОДРОБНОСТИ СОРТИРОВКИ")
    print("=" * 60)
    print(f"Дата: {created_at}")
    print(f"ID: {session.get('id', 'Неизвестен')}")
    print(f"Статус: {status}")
    print(f"Всего перемещено: {total_operations}")
    print(f"Уже восстановлено: {restored_operations}")
    print(f"Осталось операций: {remaining_operations}")

    print("\nОПЕРАЦИИ")
    print("-" * 60)

    if not operations:
        print("В этой сортировке нет оставшихся операций.")

    else:
        for index, operation in enumerate(operations, start=1):
            original = Path(operation["original"])
            destination = Path(operation["destination"])

            print(f"\n{index}. {original.name}")
            print(f"   Исходный путь: {original}")
            print(f"   После сортировки: {destination}")
            print(f"   ID операции: {operation['operation_id']}")

            if destination.exists():
                print("   Состояние: файл найден после сортировки.")
            else:
                print("   Состояние: файл по пути назначения не найден.")

    print("\n" + "=" * 60)

    if session["status"] == "undone":
        return

    if not operations:
        return

    confirmation = input(
        "\nОтменить именно эту сортировку? (да/нет): "
    ).strip().lower()

    if confirmation == "да":
        undo_session(folder, session_index)
    else:
        print("Отмена не выполнена.")


def view_history(folder):
    history = load_history(folder)

    if history is None:
        print("Не удалось открыть историю.")
        return

    sessions = history["sessions"]

    print("\nИСТОРИЯ СОРТИРОВОК")
    print("=" * 50)
    print(f"Папка: {folder}")

    if not sessions:
        print("\nИстория пока пуста.")
        return

    for index, session in reversed(list(enumerate(sessions, start=1))):
        created_at = format_session_date(
            session.get("created_at", "Дата неизвестна")
        )

        total_operations = session.get(
            "total_operations",
            len(session["operations"])
        )

        status = (
            "Активна"
            if session["status"] == "active"
            else "Отменена"
        )

        print(f"\n{index}. {created_at}")
        print(f"   Перемещено файлов: {total_operations}")
        print(f"   Осталось операций: {len(session['operations'])}")
        print(f"   Статус: {status}")
        print(f"   ID: {session.get('id', 'Неизвестен')}")

    print("\n" + "=" * 50)
    print(f"Всего сортировок: {len(sessions)}")

    selection = input(
        "\nВведи номер сортировки для подробного просмотра "
        "или нажми Enter для возврата: "
    ).strip()

    if not selection:
        return

    try:
        session_index = int(selection) - 1

    except ValueError:
        print("Ошибка: необходимо ввести номер сортировки.")
        return

    view_session_details(folder, session_index)


def preview_sorting(folder, categories):
    print("\nПРЕДВАРИТЕЛЬНЫЙ ПРОСМОТР")
    print("=" * 40)

    for file in folder.iterdir():
        if not file.is_file():
            continue

        if is_internal_file(file):
            continue

        category = get_category(file, categories)
        destination = folder / category / file.name

        print(f"{file.name} → {destination}")


def sort_files(folder, categories):
    history = load_history(folder)

    if history is None:
        print("Сортировка отменена: журнал недоступен.")
        return

    operations = []
    moved_count = 0

    for file in list(folder.iterdir()):
        if not file.is_file():
            continue

        if is_internal_file(file):
            continue

        category = get_category(file, categories)
        category_folder = folder / category

        try:
            category_folder.mkdir(exist_ok=True)

            destination = get_unique_path(
                category_folder / file.name
            )

            shutil.move(str(file), str(destination))

            operations.append({
                "operation_id": str(uuid.uuid4()),
                "original": str(file),
                "destination": str(destination)
            })

            print(f"Перемещён: {file.name} → {category}")
            moved_count += 1

        except OSError as error:
            print(f"Ошибка при перемещении {file.name}: {error}")

    if operations:
        session = {
            "id": datetime.now().strftime("%Y%m%d_%H%M%S_%f"),
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "status": "active",
            "operations": operations,
            "total_operations": len(operations)
        }

        history["sessions"].append(session)

        if not save_history(history, folder):
            print("ВНИМАНИЕ: файлы перемещены, но история не сохранена!")

    print(f"\nСортировка завершена. Перемещено файлов: {moved_count}")


def undo_sorting(folder):
    history = load_history(folder)

    if history is None:
        print("Отмена невозможна: журнал недоступен.")
        return

    sessions = history["sessions"]

    active_session_index = None

    for index in range(len(sessions) - 1, -1, -1):
        if sessions[index]["status"] == "active":
            active_session_index = index
            break

    if active_session_index is None:
        print("Нет сортировок, доступных для отмены.")
        return

    undo_session(folder, active_session_index)


def main():
    print("FILE ORGANIZER")
    print("=" * 40)

    storage_info = storage.initialize_storage()

    if storage_info is None:
        print("Не удалось запустить программу: хранилище недоступно.")
        return

    print(f"Хранилище: {storage_info['root']}")

    categories = load_categories()

    if categories is None:
        print("Работа программы остановлена.")
        return

    folder_path = input("Укажи путь к папке: ").strip().strip('"')
    folder = Path(folder_path)

    if not folder.exists():
        print("Ошибка: такой папки не существует.")
        return

    if not folder.is_dir():
        print("Ошибка: указанный путь не является папкой.")
        return

    folder = folder.resolve()

    preview_sorting(folder, categories)

    print("\n1. Выполнить сортировку")
    print("2. Только просмотр")
    print("3. Отменить последнюю сортировку")
    print("4. Посмотреть историю сортировок")

    choice = input("\nВыбери действие: ")

    if choice == "1":
        confirmation = input(
            "Ты уверен? Файлы будут перемещены. (да/нет): "
        ).strip().lower()

        if confirmation == "да":
            sort_files(folder, categories)
        else:
            print("Сортировка отменена.")

    elif choice == "2":
        print("Режим просмотра завершён.")

    elif choice == "3":
        confirmation = input(
            "Вернуть файлы в исходное расположение? (да/нет): "
        ).strip().lower()

        if confirmation == "да":
            undo_sorting(folder)
        else:
            print("Отмена операции.")

    elif choice == "4":
        view_history(folder)

    else:
        print("Неизвестная команда.")


if __name__ == "__main__":
    main()
