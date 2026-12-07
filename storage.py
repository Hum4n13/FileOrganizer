
from pathlib import Path
from datetime import datetime
import hashlib
import json
import os
import shutil


APP_NAME = "FileOrganizer"


def get_app_data_dir():
    local_app_data = os.getenv("LOCALAPPDATA")

    if local_app_data:
        return Path(local_app_data) / APP_NAME

    return Path.home() / f".{APP_NAME.lower()}"


def initialize_storage():
    app_dir = get_app_data_dir()
    history_dir = app_dir / "history"
    backups_dir = app_dir / "backups"

    try:
        app_dir.mkdir(parents=True, exist_ok=True)
        history_dir.mkdir(exist_ok=True)
        backups_dir.mkdir(exist_ok=True)

    except OSError as error:
        print(f"Не удалось подготовить хранилище: {error}")
        return None

    return {
        "root": app_dir,
        "history": history_dir,
        "backups": backups_dir
    }


def get_folder_hash(folder):
    folder = Path(folder).resolve()
    normalized_path = os.path.normcase(str(folder))

    return hashlib.sha256(
        normalized_path.encode("utf-8")
    ).hexdigest()


def get_history_path(folder):
    folder_hash = get_folder_hash(folder)

    return (
        get_app_data_dir()
        / "history"
        / f"folder_{folder_hash}.json"
    )


def load_history(folder):
    history_path = get_history_path(folder)

    if history_path.exists():
        with open(history_path, "r", encoding="utf-8") as file:
            return json.load(file)

    legacy_path = Path(folder) / "sort_history.json"

    if legacy_path.exists():
        with open(legacy_path, "r", encoding="utf-8") as file:
            return json.load(file)

    return {"sessions": []}


def save_history(history, folder):
    history_path = get_history_path(folder)
    temp_path = history_path.with_suffix(".tmp")

    try:
        history_path.parent.mkdir(parents=True, exist_ok=True)

        with open(temp_path, "w", encoding="utf-8") as file:
            json.dump(
                history,
                file,
                ensure_ascii=False,
                indent=4
            )

        os.replace(temp_path, history_path)
        return True

    except OSError as error:
        print(f"Не удалось сохранить историю: {error}")

        if temp_path.exists():
            try:
                temp_path.unlink()
            except OSError:
                pass

        return False


def archive_legacy_history(folder):
    legacy_path = Path(folder) / "sort_history.json"

    if not legacy_path.exists():
        return True

    backups_dir = get_app_data_dir() / "backups"
    folder_name = Path(folder).name or "folder"
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")

    try:
        backups_dir.mkdir(parents=True, exist_ok=True)

        backup_path = backups_dir / (
            f"sort_history_{folder_name}_{timestamp}.json"
        )

        counter = 1

        while backup_path.exists():
            backup_path = backups_dir / (
                f"sort_history_{folder_name}_{timestamp}_{counter}.json"
            )
            counter += 1

        shutil.move(str(legacy_path), str(backup_path))

        print(f"Старая история сохранена в резервной копии: {backup_path}")
        return True

    except OSError as error:
        print(f"Не удалось перенести старую историю в резервные копии: {error}")
        return False
