from __future__ import annotations

import json
import os
import re
import string
import subprocess
import sys
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel


BASE_DIR = Path(__file__).parent
CONFIG_FILE = BASE_DIR / "config.json"
DATASETS_FILE = BASE_DIR / "datasets.json"
MODELS_FILE = BASE_DIR / "models.json"
RECORDS_FILE = BASE_DIR / "train_records.json"
RUNTIME_PYTHON = Path(r"D:\Code\Anaconda3\envs\DL\python.exe")
ACTIVE_TRAINING: dict[int, dict] = {}
ACTIVE_TESTING: dict[int, dict] = {}


def load_json(path: Path, default):
    if path.exists():
        with open(path, "r", encoding="utf-8") as file:
            return json.load(file)
    return default


def save_json(path: Path, data) -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def load_config() -> dict:
    return load_json(
        CONFIG_FILE,
        {
            "algorithm_root": r"D:\USE\heu\paper\code\front-end\front-end",
            "data_dir": "",
            "logs_dir": "",
            "models_dir": "",
            "vis_dir": "",
        },
    )


def save_config(config: dict) -> None:
    save_json(CONFIG_FILE, config)


def load_datasets() -> list:
    return load_json(DATASETS_FILE, [])


def save_datasets(datasets: list) -> None:
    save_json(DATASETS_FILE, datasets)


def load_models_list() -> list:
    return load_json(MODELS_FILE, [])


def save_models_list(models: list) -> None:
    save_json(MODELS_FILE, models)


def load_train_records() -> list:
    return load_json(RECORDS_FILE, [])


def save_train_records(records: list) -> None:
    save_json(RECORDS_FILE, records)


_config = load_config()
ALGORITHM_ROOT = Path(_config.get("algorithm_root", r"D:\USE\heu\paper\code\front-end\front-end"))

app = FastAPI(title="遥感变化检测系统 API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TrainConfig(BaseModel):
    algorithm: str = "FIMP"
    algorithm_path: str = ""
    dataset_name: str = "demo_dataset"
    data_name: str = ""
    data_path: str = ""
    log_path: str = ""
    epochs: int = 200
    batch_size: int = 16
    val_batch_size: int = 8
    lr: float = 0.001
    num_workers: int = 0
    img_width: int = 256
    img_height: int = 256
    run_name: Optional[str] = None


class TrainStopRequest(BaseModel):
    pid: Optional[int] = None


class TestStopRequest(BaseModel):
    pid: Optional[int] = None


class TestConfig(BaseModel):
    algorithm_path: str = ""
    dataset_name: str = ""
    split: str = "test"
    output_name: str = ""
    model_path: str = ""
    data_path: str = ""
    output_path: str = ""
    batch_size: int = 1
    fuse_block: int = 3


class VisualizeConfig(BaseModel):
    dataset_path: str = ""
    pred_path: str = ""
    diff_output_path: str = ""
    concat_output_path: str = ""
    split: str = "test"
    gap: int = 20
    auto_concat: bool = True


TRAIN_LOSS_RE = re.compile(r"train\s+loss\s+for\s+epoch\s+(\d+)\s+is\s+([0-9.eE+-]+)", re.IGNORECASE)
VAL_LOSS_RE = re.compile(r"val\s+loss\s+for\s+epoch\s+(\d+)\s+is\s+([0-9.eE+-]+)", re.IGNORECASE)
METRIC_RE = re.compile(
    r"acc\s*=\s*([0-9.eE+-]+)\s*,\s*mIoU\s*=\s*([0-9.eE+-]+)\s*,\s*F1_1\s*=\s*([0-9.eE+-]+)(?:\s*,\s*precision_1\s*=\s*([0-9.eE+-]+)\s*,\s*recall_1\s*=\s*([0-9.eE+-]+))?",
    re.IGNORECASE,
)


def read_text_with_fallback(path: str) -> str:
    for encoding in ("utf-8", "gb18030", "gbk", "latin-1"):
        try:
            with open(path, "r", encoding=encoding, errors="ignore") as file:
                return file.read()
        except Exception:
            continue
    return ""


def parse_log_file(log_path: str) -> Dict:
    result = {
        "train_losses": [],
        "val_losses": [],
        "f1_scores": [],
        "miou_scores": [],
        "precision_scores": [],
        "recall_scores": [],
        "acc_scores": [],
    }

    if not log_path or not os.path.exists(log_path):
        return result

    content = read_text_with_fallback(log_path)
    if not content:
        return result

    for match in TRAIN_LOSS_RE.finditer(content):
        result["train_losses"].append(
            {"epoch": int(match.group(1)), "loss": float(match.group(2))}
        )

    for match in VAL_LOSS_RE.finditer(content):
        result["val_losses"].append(
            {"epoch": int(match.group(1)), "loss": float(match.group(2))}
        )

    for match in METRIC_RE.finditer(content):
        result["acc_scores"].append(float(match.group(1)))
        result["f1_scores"].append(float(match.group(3)))
        result["miou_scores"].append(float(match.group(2)))
        result["precision_scores"].append(float(match.group(4)) if match.group(4) else 0.0)
        result["recall_scores"].append(float(match.group(5)) if match.group(5) else 0.0)

    return result


def format_file_size(size_bytes: int) -> str:
    value = float(size_bytes)
    for unit in ["B", "KB", "MB", "GB"]:
        if value < 1024:
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def get_configured_algorithm_root() -> Path:
    config = load_config()
    return Path(config.get("algorithm_root") or ALGORITHM_ROOT)


def get_runtime_python() -> str:
    if RUNTIME_PYTHON.exists():
        return str(RUNTIME_PYTHON)
    return sys.executable


def run_command_capture(command: list[str], cwd: Path) -> dict:
    process = subprocess.Popen(
        command,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="ignore",
        bufsize=1,
    )
    output_lines: list[str] = []
    assert process.stdout is not None
    for line in process.stdout:
        if line:
            output_lines.append(line.rstrip())
    return_code = process.wait()
    return {
        "return_code": return_code,
        "output": "\n".join(output_lines).strip(),
    }


def list_image_files(directory: Path, limit: int = 30) -> list[dict]:
    if not directory.exists() or not directory.is_dir():
        return []

    items = []
    for path in sorted(
        [item for item in directory.iterdir() if item.suffix.lower() in {".png", ".jpg", ".jpeg"}],
        key=lambda item: item.stat().st_mtime,
        reverse=True,
    )[:limit]:
        items.append(
            {
                "name": path.name,
                "path": str(path),
                "modified": datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            }
        )
    return items


def normalize_model_record(model: dict) -> dict:
    model["id"] = model.get("id") or uuid.uuid4().hex
    algorithm_path = model.get("algorithm_path", "")
    weight_path = model.get("weight_path", "")
    if not algorithm_path and model.get("path"):
        candidate = Path(model["path"])
        if candidate.is_dir():
            algorithm_path = str(candidate)
        else:
            weight_path = str(candidate)

    if not model.get("path"):
        model["path"] = weight_path or algorithm_path

    model["algorithm_path"] = algorithm_path
    model["weight_path"] = weight_path
    model_name = model.get("model_name") or model.get("name") or ""
    weight_name = model.get("weight_name") or model.get("filename") or ""
    if not model_name and algorithm_path:
        model_name = Path(algorithm_path).name
    if not weight_name and weight_path:
        weight_name = Path(weight_path).name
    model["model_name"] = model_name
    model["weight_name"] = weight_name
    model["name"] = model_name
    model["filename"] = weight_name
    return model


def versioned_model_name(base_name: str, existing_names: list[str]) -> str:
    base = (base_name or "model").strip()
    if base not in existing_names:
        return base

    suffix_re = re.compile(r"^(.*)_V(\d+)$", re.IGNORECASE)
    match = suffix_re.match(base)
    root = match.group(1) if match else base
    max_version = 0
    for name in existing_names:
        name_match = suffix_re.match(name)
        if name == root:
            max_version = max(max_version, 1)
        elif name_match and name_match.group(1) == root:
            max_version = max(max_version, int(name_match.group(2)))

    return f"{root}_V{max_version + 1}"


def strip_model_version(name: str) -> str:
    value = (name or "").strip()
    match = re.match(r"^(.*)_V\d+$", value, re.IGNORECASE)
    return (match.group(1) if match else value).strip()


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def write_train_launcher(
    launcher_path: Path,
    workdir: Path,
    command: list[str],
    title: str,
) -> None:
    command_line = subprocess.list2cmdline(command)
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f'title {title}',
        f'cd /d "{workdir}"',
        "echo ========================================",
        "echo Training started in real terminal mode.",
        "echo ========================================",
        "echo.",
        "echo Command:",
        f"echo {command_line}",
        "echo.",
        command_line,
        "set EXIT_CODE=%ERRORLEVEL%",
        "echo.",
        'echo ========================================',
        'echo Training process finished. Exit code: %EXIT_CODE%',
        'echo ========================================',
        "exit /b %EXIT_CODE%",
    ]
    launcher_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def build_model_record(payload: dict) -> dict:
    algorithm_path = payload.get("algorithm_path", "").strip()
    weight_path = payload.get("weight_path", "").strip()

    algorithm_dir = Path(algorithm_path) if algorithm_path else None
    weight_file = Path(weight_path) if weight_path else None

    size_mb = 0.0
    modified = ""
    if weight_file and weight_file.exists() and weight_file.is_file():
        size_mb = round(weight_file.stat().st_size / (1024 * 1024), 2)
        modified = datetime.fromtimestamp(weight_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
    elif algorithm_dir and algorithm_dir.exists():
        modified = datetime.fromtimestamp(algorithm_dir.stat().st_mtime).strftime("%Y-%m-%d %H:%M")

    model_name = (payload.get("model_name") or payload.get("name") or "").strip()
    if not model_name:
        model_name = algorithm_dir.name if algorithm_dir else "model"
    weight_name = (payload.get("weight_name") or payload.get("filename") or "").strip()
    if not weight_name:
        weight_name = weight_file.name if weight_file else ""

    return {
        "id": payload.get("id") or uuid.uuid4().hex,
        "model_name": model_name,
        "weight_name": weight_name,
        "name": model_name,
        "filename": weight_name,
        "path": weight_path or algorithm_path,
        "algorithm_path": algorithm_path,
        "weight_path": weight_path,
        "dataset": payload.get("dataset", ""),
        "run": payload.get("run", ""),
        "size_mb": size_mb,
        "modified": modified,
        "source": payload.get("source", "manual"),
    }


def resolve_script_root(explicit_algorithm_path: str, model_path: str, script_name: str) -> Path:
    if explicit_algorithm_path:
        return Path(explicit_algorithm_path)

    if model_path:
        model_file = Path(model_path)
        for candidate in [model_file.parent, *model_file.parents]:
            if (candidate / script_name).exists():
                return candidate

    return get_configured_algorithm_root()


def resolve_train_run_name(log_root: Path, dataset_name: str, requested_run_name: Optional[str]) -> str:
    if requested_run_name:
        return requested_run_name if requested_run_name.startswith("run_") else f"run_{requested_run_name}"

    dataset_root = log_root / dataset_name
    ensure_dir(dataset_root)
    existing = sorted(
        entry.name for entry in dataset_root.iterdir() if entry.is_dir() and entry.name.startswith("run_")
    )
    if existing:
        next_index = int(existing[-1].split("_")[-1]) + 1
    else:
        next_index = 0
    return f"run_{next_index:04d}"


def read_log_content(path: str, max_lines: int = 200) -> str:
    if not path:
        return ""
    log_path = Path(path)
    if not log_path.exists() or not log_path.is_file():
        return ""

    with open(log_path, "r", encoding="utf-8", errors="ignore") as file:
        content = file.read()

    if not content:
        return ""

    separators = re.findall(r"[\r\n]+", content)
    chunks = re.split(r"[\r\n]+", content)
    if len(chunks) <= max_lines:
        return content

    trimmed_chunks = chunks[-max_lines:]
    trimmed_separators = separators[-(len(trimmed_chunks) - 1) :] if len(trimmed_chunks) > 1 else []
    result_parts = [trimmed_chunks[0]]
    for separator, chunk in zip(trimmed_separators, trimmed_chunks[1:]):
        result_parts.append(separator)
        result_parts.append(chunk)
    return "".join(result_parts)


def start_stream_forwarder(stream, targets: list) -> threading.Thread:
    def _forward() -> None:
        try:
            for chunk in stream:
                for target in targets:
                    target.write(chunk)
                    target.flush()
        finally:
            stream.close()

    thread = threading.Thread(target=_forward, daemon=True)
    thread.start()
    return thread


def finalize_process_meta(meta: Optional[dict]) -> None:
    if not meta:
        return

    for thread in meta.get("threads", []):
        if thread and thread.is_alive():
            thread.join(timeout=1)

    for handle_name in ("log_file", "error_file"):
        handle = meta.get(handle_name)
        if handle and not handle.closed:
            handle.close()


def cleanup_finished_training() -> None:
    finished = []
    for pid, meta in ACTIVE_TRAINING.items():
        process = meta["process"]
        if process.poll() is not None:
            finalize_process_meta(meta)
            finished.append(pid)
    for pid in finished:
        ACTIVE_TRAINING.pop(pid, None)


def cleanup_finished_testing() -> None:
    finished = []
    for pid, meta in ACTIVE_TESTING.items():
        process = meta["process"]
        if process.poll() is not None:
            finalize_process_meta(meta)
            finished.append(pid)
    for pid in finished:
        ACTIVE_TESTING.pop(pid, None)


def stop_training_process(pid: int) -> bool:
    cleanup_finished_training()
    meta = ACTIVE_TRAINING.get(pid)
    process = meta["process"] if meta else None

    if process and process.poll() is None:
        subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        process.wait(timeout=10)
        finalize_process_meta(meta)
        ACTIVE_TRAINING.pop(pid, None)
        return True

    try:
        result = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ACTIVE_TRAINING.pop(pid, None)
        return result.returncode == 0
    except Exception:
        return False


def stop_testing_process(pid: int) -> bool:
    cleanup_finished_testing()
    meta = ACTIVE_TESTING.get(pid)
    process = meta["process"] if meta else None

    if process and process.poll() is None:
        result = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        finalize_process_meta(meta)
        ACTIVE_TESTING.pop(pid, None)
        return result.returncode == 0 or result.returncode == 128

    try:
        result = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        ACTIVE_TESTING.pop(pid, None)
        return result.returncode == 0 or result.returncode == 128
    except Exception:
        return False


@app.get("/")
async def root():
    return {
        "message": "遥感变化检测系统 API",
        "algorithm_root": str(ALGORITHM_ROOT),
        "status": "running",
    }


@app.get("/api/filesystem/browse")
async def browse_filesystem(path: str = "", type: str = "directory"):
    if not path:
        path = str(get_configured_algorithm_root())

    target_path = Path(path)
    if not target_path.exists():
        return {"error": "路径不存在", "path": path, "items": []}

    items: List[dict] = []
    if target_path.is_dir():
        try:
            for item in sorted(target_path.iterdir(), key=lambda entry: (not entry.is_dir(), entry.name.lower())):
                if item.name.startswith("."):
                    continue

                item_info = {
                    "name": item.name,
                    "path": str(item),
                    "is_dir": item.is_dir(),
                }

                if item.is_file():
                    item_info["size"] = item.stat().st_size
                    item_info["size_str"] = format_file_size(item.stat().st_size)
                    item_info["ext"] = item.suffix
                else:
                    try:
                        item_info["items_count"] = sum(
                            1 for child in item.iterdir() if not child.name.startswith(".")
                        )
                    except PermissionError:
                        item_info["items_count"] = 0

                items.append(item_info)
        except PermissionError:
            return {"error": "无权限访问", "path": path, "items": []}

    return {
        "path": str(target_path),
        "parent": str(target_path.parent) if target_path.parent != target_path else None,
        "items": items,
    }


@app.get("/api/filesystem/drives")
async def get_drives():
    drives = []
    for letter in string.ascii_uppercase:
        drive = f"{letter}:\\"
        if Path(drive).exists():
            drives.append({"name": f"{letter}盘", "path": drive})
    return drives


@app.get("/api/filesystem/quick-paths")
async def get_quick_paths():
    root_dir = get_configured_algorithm_root()
    return {
        "algorithm_root": str(root_dir),
        "data_dir": str(root_dir / "data"),
        "logs_dir": str(root_dir / "logs"),
        "vis_dir": str(root_dir / "vis"),
        "configs_dir": str(root_dir / "configs"),
    }


@app.get("/api/datasets")
async def list_datasets():
    datasets = load_datasets()
    config = load_config()
    data_dir = Path(config.get("data_dir") or (get_configured_algorithm_root() / "data"))

    if data_dir.exists():
        for dataset_dir in data_dir.iterdir():
            if dataset_dir.is_dir() and not any(ds.get("path") == str(dataset_dir) for ds in datasets):
                datasets.append({"name": dataset_dir.name, "path": str(dataset_dir), "source": "auto"})

    for dataset in datasets:
        path = Path(dataset["path"])
        dataset["exists"] = path.exists()
        dataset["train_count"] = 0
        dataset["test_count"] = 0
        if path.exists():
            train_file = path / "list" / "train.txt"
            test_file = path / "list" / "test.txt"
            if train_file.exists():
                with open(train_file, "r", encoding="utf-8") as file:
                    dataset["train_count"] = len([line for line in file if line.strip()])
            if test_file.exists():
                with open(test_file, "r", encoding="utf-8") as file:
                    dataset["test_count"] = len([line for line in file if line.strip()])

    return datasets


@app.post("/api/datasets")
async def add_dataset(dataset: dict):
    datasets = load_datasets()
    if any(ds.get("path") == dataset.get("path") for ds in datasets):
        return {"status": "exists", "message": "数据集已存在"}

    datasets.append({"name": dataset["name"], "path": dataset["path"], "source": "manual"})
    save_datasets(datasets)
    return {"status": "success"}


@app.put("/api/datasets/{name}")
async def update_dataset(name: str, payload: dict):
    datasets = load_datasets()
    target = next((item for item in datasets if item.get("name") == name), None)
    if not target:
        return {"status": "error", "message": "dataset not found"}

    new_name = (payload.get("name") or target.get("name") or "").strip()
    new_path = (payload.get("path") or target.get("path") or "").strip()
    if not new_name or not new_path:
        return {"status": "error", "message": "invalid dataset payload"}

    if any(item.get("name") == new_name and item.get("name") != name for item in datasets):
        return {"status": "error", "message": "dataset name already exists"}

    target["name"] = new_name
    target["path"] = new_path
    target["source"] = target.get("source", "manual")
    save_datasets(datasets)
    return {"status": "success", "dataset": target}


@app.delete("/api/datasets/{name}")
async def delete_dataset(name: str):
    datasets = [dataset for dataset in load_datasets() if dataset["name"] != name]
    save_datasets(datasets)
    return {"status": "success"}


@app.get("/api/models")
async def list_models():
    raw_models = load_models_list()
    models = [normalize_model_record(dict(model)) for model in raw_models]
    save_models_list(models)
    config = load_config()
    log_dir = Path(config.get("logs_dir") or (get_configured_algorithm_root() / "logs"))

    if log_dir.exists():
        for dataset_dir in log_dir.iterdir():
            if not dataset_dir.is_dir():
                continue
            for run_dir in dataset_dir.iterdir():
                if not (run_dir.is_dir() and run_dir.name.startswith("run_")):
                    continue
                for weight_file in run_dir.glob("*.pth"):
                    if any((model.get("weight_path") or model.get("path")) == str(weight_file) for model in models):
                        continue
                    models.append(
                        {
                            "name": weight_file.stem,
                            "filename": weight_file.name,
                            "path": str(weight_file),
                            "algorithm_path": str(get_configured_algorithm_root()),
                            "weight_path": str(weight_file),
                            "dataset": dataset_dir.name,
                            "run": run_dir.name,
                            "size_mb": round(weight_file.stat().st_size / (1024 * 1024), 2),
                            "modified": datetime.fromtimestamp(weight_file.stat().st_mtime).strftime(
                                "%Y-%m-%d %H:%M"
                            ),
                            "source": "auto",
                        }
                    )

    models.sort(key=lambda item: item.get("modified", ""), reverse=True)
    return models


@app.post("/api/models")
async def add_model(model: dict):
    models = [normalize_model_record(item) for item in load_models_list()]
    record = build_model_record(model)
    record["model_name"] = versioned_model_name(record["model_name"], [item.get("model_name", item.get("name", "")) for item in models])
    record["name"] = record["model_name"]
    unique_key = record.get("weight_path") or record.get("algorithm_path") or record.get("path")

    if any((item.get("weight_path") or item.get("algorithm_path") or item.get("path")) == unique_key for item in models):
        return {"status": "exists", "message": "模型已存在"}

    models.append(record)
    save_models_list(models)
    return {"status": "success", "model": record}


@app.put("/api/models/{model_id}")
async def update_model(model_id: str, payload: dict):
    models = [normalize_model_record(item) for item in load_models_list()]
    target = next((item for item in models if item.get("id") == model_id), None)
    if not target:
        fallback_name = (payload.get("name") or "").strip()
        fallback_algorithm_path = (payload.get("algorithm_path") or "").strip()
        fallback_weight_path = (payload.get("weight_path") or "").strip()
        target = next(
            (
                item
                for item in models
                if (
                    (fallback_weight_path and item.get("weight_path") == fallback_weight_path)
                    or (fallback_algorithm_path and item.get("algorithm_path") == fallback_algorithm_path)
                    or (fallback_name and item.get("name") == fallback_name)
                )
            ),
            None,
        )
    if not target:
        return {"status": "error", "message": "model not found"}

    model_id = target.get("id") or model_id

    updated = build_model_record({**target, **payload, "id": model_id})
    updated["model_name"] = versioned_model_name(
        updated["model_name"],
        [item.get("model_name", item.get("name", "")) for item in models if item.get("id") != model_id],
    )
    updated["name"] = updated["model_name"]

    for index, item in enumerate(models):
        if item.get("id") == model_id:
            models[index] = updated
            break

    save_models_list(models)
    return {"status": "success", "model": updated}


@app.post("/api/models/save-best")
async def save_best_model(payload: dict):
    models = [normalize_model_record(item) for item in load_models_list()]
    record = build_model_record(payload)
    record["source"] = payload.get("source", "best_weight")

    target_model_name = record.get("model_name", "").strip()
    target_algorithm_path = record.get("algorithm_path", "").strip()
    target_weight_path = record.get("weight_path", "").strip()
    same_algorithm_models = [
        item for item in models if item.get("algorithm_path", "").strip() == target_algorithm_path
    ]
    base_model_name = strip_model_version(target_model_name)
    if same_algorithm_models:
        explicit_base = next(
            (
                item.get("model_name", item.get("name", "")).strip()
                for item in same_algorithm_models
                if item.get("model_name", item.get("name", "")).strip()
                and strip_model_version(item.get("model_name", item.get("name", "")).strip())
                == item.get("model_name", item.get("name", "")).strip()
            ),
            "",
        )
        base_model_name = explicit_base or strip_model_version(
            same_algorithm_models[0].get("model_name", same_algorithm_models[0].get("name", ""))
        ) or base_model_name
    target_model_name = base_model_name or target_model_name

    existing_same_weight = next(
        (
            item
            for item in models
            if strip_model_version(item.get("model_name", item.get("name", ""))) == target_model_name
            and item.get("algorithm_path", "") == target_algorithm_path
            and item.get("weight_path", "") == target_weight_path
        ),
        None,
    )
    if existing_same_weight:
        existing_same_weight.update(record)
        save_models_list(models)
        return {"status": "success", "model": existing_same_weight}

    target_without_weight = next(
        (
            item
            for item in models
            if strip_model_version(item.get("model_name", item.get("name", ""))) == target_model_name
            and item.get("algorithm_path", "") == target_algorithm_path
            and not item.get("weight_path")
        ),
        None,
    )

    if target_without_weight:
        updated = build_model_record({**target_without_weight, **record, "id": target_without_weight.get("id")})
        updated["source"] = record["source"]
        for index, item in enumerate(models):
            if item.get("id") == target_without_weight.get("id"):
                models[index] = updated
                break
        save_models_list(models)
        return {"status": "success", "model": updated}

    existing_names = [item.get("model_name", item.get("name", "")) for item in same_algorithm_models] or [
        item.get("model_name", item.get("name", "")) for item in models
    ]
    record["model_name"] = versioned_model_name(target_model_name or record["model_name"], existing_names)
    record["name"] = record["model_name"]
    models.append(record)
    save_models_list(models)
    return {"status": "success", "model": record}


@app.delete("/api/models/{model_id}")
async def delete_model(model_id: str):
    models = [model for model in load_models_list() if model.get("id") != model_id]
    save_models_list(models)
    return {"status": "success"}


@app.post("/api/train/start")
async def start_training(config: TrainConfig):
    cleanup_finished_training()
    algorithm_root = Path(config.algorithm_path or get_configured_algorithm_root())
    train_script = algorithm_root / "train.py"
    if not train_script.exists():
        return {"status": "error", "message": f"未找到训练脚本: {train_script}"}

    dataset_cli_name = (config.data_name or config.dataset_name).strip()
    dataset_path = config.data_path or str(algorithm_root / "data" / config.dataset_name)
    log_root = Path(config.log_path or str(algorithm_root / "logs"))
    run_name = resolve_train_run_name(log_root, config.dataset_name, config.run_name)
    run_dir = log_root / config.dataset_name / run_name
    ensure_dir(run_dir)
    train_log_path = run_dir / "train.log"
    train_error_path = run_dir / "error.log"

    cmd = [
        get_runtime_python(),
        "-u",
        str(train_script),
        "--dataname",
        dataset_cli_name,
        "--datapath",
        dataset_path,
        "--logpath",
        str(log_root),
        "--epoch",
        str(config.epochs),
        "--train_batchsize",
        str(config.batch_size),
        "--val_batchsize",
        str(config.val_batch_size),
        "--lr",
        str(config.lr),
        "--num_workers",
        str(config.num_workers),
        "--inWidth",
        str(config.img_width),
        "--inHeight",
        str(config.img_height),
    ]

    cmd.extend(["--run_name", run_name])
    log_file = open(train_log_path, "a", encoding="utf-8")
    error_file = open(train_error_path, "a", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=str(algorithm_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
        bufsize=1,
    )
    stdout_thread = start_stream_forwarder(process.stdout, [log_file])
    stderr_thread = start_stream_forwarder(process.stderr, [log_file, error_file])
    ACTIVE_TRAINING[process.pid] = {
        "process": process,
        "log_file": log_file,
        "error_file": error_file,
        "threads": [stdout_thread, stderr_thread],
        "log_path": str(train_log_path),
        "error_path": str(train_error_path),
        "run_dir": str(run_dir),
        "command": cmd,
        "workdir": str(algorithm_root),
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return {
        "status": "started",
        "pid": process.pid,
        "command": " ".join(cmd),
        "workdir": str(algorithm_root),
        "run_name": run_name,
        "run_dir": str(run_dir),
        "log_path": str(train_log_path),
        "error_path": str(train_error_path),
        "config": config.dict(),
    }


@app.post("/api/train/stop")
async def stop_training(request: TrainStopRequest):
    cleanup_finished_training()
    pid = request.pid
    if pid is None:
        if not ACTIVE_TRAINING:
            return {"status": "idle", "message": "当前没有训练进程"}
        pid = next(reversed(ACTIVE_TRAINING))

    stopped = stop_training_process(pid)
    if not stopped:
        return {"status": "error", "message": f"未能停止进程 {pid}", "pid": pid}

    return {"status": "stopped", "pid": pid, "message": f"已停止训练进程 {pid}"}


@app.get("/api/train/status")
async def get_train_status():
    cleanup_finished_training()
    active = []
    for pid, meta in ACTIVE_TRAINING.items():
        active.append(
            {
                "pid": pid,
                "command": " ".join(meta["command"]),
                "workdir": meta["workdir"],
                "started_at": meta["started_at"],
                "mode": meta.get("mode", "pipe"),
                "run_dir": meta.get("run_dir", ""),
            }
        )
    return {"active": active}


@app.post("/api/test/start")
async def start_test(config: TestConfig):
    cleanup_finished_testing()
    algorithm_root = resolve_script_root(config.algorithm_path, config.model_path, "test.py")
    test_script = algorithm_root / "test.py"
    if not test_script.exists():
        return {"status": "error", "message": f"未找到测试脚本: {test_script}"}

    model_root = algorithm_root
    ensure_dir(model_root)
    test_log_path = model_root / "test.log"
    test_error_path = model_root / "test_error.log"
    output_root = Path(config.output_path) if config.output_path else (model_root / "vis")
    ensure_dir(output_root)
    output_name = (config.output_name or config.dataset_name or Path(config.data_path).name or "test_output").strip()
    output_name = output_name.replace("\\", "_").replace("/", "_")

    cmd = [
        get_runtime_python(),
        "-u",
        str(test_script),
        "--dataname",
        output_name,
        "--datapath",
        config.data_path,
        "--modelpath",
        config.model_path,
        "--vispath",
        str(output_root),
        "--test_batchsize",
        str(config.batch_size),
        "--fuse_block",
        str(config.fuse_block),
    ]

    log_file = open(test_log_path, "w", encoding="utf-8")
    error_file = open(test_error_path, "w", encoding="utf-8")
    process = subprocess.Popen(
        cmd,
        cwd=str(algorithm_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="ignore",
        bufsize=1,
    )
    stdout_thread = start_stream_forwarder(process.stdout, [log_file])
    stderr_thread = start_stream_forwarder(process.stderr, [log_file, error_file])
    ACTIVE_TESTING[process.pid] = {
        "process": process,
        "log_file": log_file,
        "error_file": error_file,
        "threads": [stdout_thread, stderr_thread],
        "log_path": str(test_log_path),
        "error_path": str(test_error_path),
        "command": cmd,
        "workdir": str(algorithm_root),
        "started_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    return {
        "status": "started",
        "pid": process.pid,
        "command": " ".join(cmd),
        "workdir": str(algorithm_root),
        "log_path": str(test_log_path),
        "error_path": str(test_error_path),
        "output_root": str(output_root),
        "output_name": output_name,
        "config": config.dict(),
    }


@app.get("/api/test/status")
async def get_test_status():
    cleanup_finished_testing()
    active = []
    for pid, meta in ACTIVE_TESTING.items():
        active.append(
            {
                "pid": pid,
                "command": " ".join(meta["command"]),
                "workdir": meta["workdir"],
                "started_at": meta["started_at"],
            }
        )
    return {"active": active}


@app.post("/api/test/stop")
async def stop_test(request: TestStopRequest):
    cleanup_finished_testing()
    pid = request.pid
    if pid is None:
        if not ACTIVE_TESTING:
            return {"status": "idle", "message": "当前没有测试进程"}
        pid = next(reversed(ACTIVE_TESTING))
    elif pid not in ACTIVE_TESTING and not ACTIVE_TESTING:
        return {"status": "idle", "message": f"进程 {pid} 已结束", "pid": pid}

    stopped = stop_testing_process(pid)
    if not stopped:
        return {"status": "error", "message": f"未能停止进程 {pid}", "pid": pid}

    return {"status": "stopped", "pid": pid, "message": f"已停止测试进程 {pid}"}


@app.get("/api/logs/parse")
async def parse_logs(file_path: str):
    if not file_path:
        return {"error": "请提供日志文件路径"}
    return parse_log_file(file_path)


@app.get("/api/logs/content")
async def get_log_content(path: str, max_lines: int = 200):
    return {
        "path": path,
        "content": read_log_content(path, max_lines=max_lines),
    }


@app.get("/api/files/image")
async def get_image_file(path: str):
    image_path = Path(path)
    if not image_path.exists() or not image_path.is_file():
        return {"status": "error", "message": "image not found", "path": path}
    return FileResponse(image_path)


@app.get("/api/visualize/images")
async def get_visualize_images(root: str, limit: int = 30):
    return {
        "root": root,
        "images": list_image_files(Path(root), limit=limit),
    }


@app.post("/api/visualize/diff")
async def generate_visual_diff(config: VisualizeConfig):
    script_path = BASE_DIR / "visualize_draw_difference.py"
    output_dir = Path(config.diff_output_path)
    ensure_dir(output_dir)

    command = [
        get_runtime_python(),
        str(script_path),
        "--dataset_path",
        config.dataset_path,
        "--pred_dir",
        config.pred_path,
        "--output_dir",
        str(output_dir),
        "--split",
        config.split or "test",
    ]
    result = run_command_capture(command, BASE_DIR)
    status = "success" if result["return_code"] == 0 else "error"
    return {
        "status": status,
        "output": result["output"],
        "images": list_image_files(output_dir),
        "output_dir": str(output_dir),
        "command": " ".join(command),
    }


@app.post("/api/visualize/concat")
async def generate_visual_concat(config: VisualizeConfig):
    script_path = BASE_DIR / "visualize_concat_images.py"
    output_dir = Path(config.concat_output_path)
    ensure_dir(output_dir)

    command = [
        get_runtime_python(),
        str(script_path),
        "--dataset_path",
        config.dataset_path,
        "--pred_dir",
        config.pred_path,
        "--diff_dir",
        config.diff_output_path,
        "--output_dir",
        str(output_dir),
        "--gap",
        str(config.gap),
        "--split",
        config.split,
    ]
    result = run_command_capture(command, BASE_DIR)
    status = "success" if result["return_code"] == 0 else "error"
    return {
        "status": status,
        "output": result["output"],
        "images": list_image_files(output_dir),
        "output_dir": str(output_dir),
        "command": " ".join(command),
    }


@app.post("/api/visualize/all")
async def generate_visual_all(config: VisualizeConfig):
    diff_result = await generate_visual_diff(config)
    if diff_result.get("status") != "success":
        return diff_result

    concat_result = None
    if config.auto_concat:
        concat_result = await generate_visual_concat(config)
        if concat_result.get("status") != "success":
            return concat_result

    preview_root = Path(config.concat_output_path if config.auto_concat else config.diff_output_path)
    return {
        "status": "success",
        "output": "\n\n".join(
            part for part in [diff_result.get("output", ""), concat_result.get("output", "") if concat_result else ""] if part
        ),
        "images": list_image_files(preview_root),
        "output_dir": str(preview_root),
    }


@app.get("/api/logs/list")
async def list_logs():
    log_files = []
    logs_dir = get_configured_algorithm_root() / "logs"
    if logs_dir.exists():
        for dataset_dir in logs_dir.iterdir():
            if not dataset_dir.is_dir():
                continue
            for run_dir in dataset_dir.iterdir():
                if not (run_dir.is_dir() and run_dir.name.startswith("run_")):
                    continue
                train_log = run_dir / "train.log"
                fallback_log = run_dir / "log.txt"
                log_file = train_log if train_log.exists() else fallback_log
                if log_file.exists():
                    log_files.append(
                        {
                            "name": f"{dataset_dir.name}/{run_dir.name}",
                            "path": str(log_file),
                            "dataset": dataset_dir.name,
                            "run": run_dir.name,
                            "modified": datetime.fromtimestamp(log_file.stat().st_mtime).strftime(
                                "%Y-%m-%d %H:%M"
                            ),
                        }
                    )

    log_files.sort(key=lambda item: item["modified"], reverse=True)
    return log_files


@app.get("/api/weights/list")
async def list_weight_files(root: str = ""):
    weight_files = []
    base_root = Path(root) if root else (get_configured_algorithm_root() / "logs")
    if not base_root.exists():
        return weight_files

    candidates = [base_root] if base_root.is_dir() else [base_root.parent]
    seen = set()

    for candidate_root in candidates:
        for weight_file in candidate_root.rglob("*.pth"):
            if str(weight_file) in seen:
                continue
            seen.add(str(weight_file))
            parent = weight_file.parent
            weight_files.append(
                {
                    "name": weight_file.name,
                    "path": str(weight_file),
                    "run": parent.name,
                    "dataset": parent.parent.name if parent.parent != parent else "",
                    "modified": datetime.fromtimestamp(weight_file.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                    "size_mb": round(weight_file.stat().st_size / (1024 * 1024), 2),
                }
            )

    weight_files.sort(key=lambda item: item["modified"], reverse=True)
    return weight_files


@app.get("/api/config")
async def get_config():
    config = load_config()
    root_dir = Path(config.get("algorithm_root", ""))
    if root_dir.exists():
        config.setdefault("data_dir", str(root_dir / "data"))
        config.setdefault("logs_dir", str(root_dir / "logs"))
        config.setdefault("vis_dir", str(root_dir / "vis"))
    return config


@app.post("/api/config")
async def update_config(config: dict):
    save_config(config)
    global ALGORITHM_ROOT
    ALGORITHM_ROOT = Path(config.get("algorithm_root", ""))
    return {"status": "success", "config": config}


@app.get("/api/system/info")
async def get_system_info():
    import psutil

    gpu_info = {"available": False}
    try:
        import GPUtil

        gpus = GPUtil.getGPUs()
        if gpus:
            gpu = gpus[0]
            gpu_info = {
                "available": True,
                "name": gpu.name,
                "load": gpu.load * 100,
                "memory_used": gpu.memoryUsed,
                "memory_total": gpu.memoryTotal,
                "memory_percent": (gpu.memoryUsed / gpu.memoryTotal) * 100,
                "temperature": gpu.temperature,
            }
    except Exception:
        pass

    memory = psutil.virtual_memory()
    return {
        "gpu": gpu_info,
        "memory": {
            "total_gb": round(memory.total / (1024**3), 2),
            "used_gb": round(memory.used / (1024**3), 2),
            "percent": memory.percent,
        },
        "algorithm_root": str(get_configured_algorithm_root()),
        "python": sys.executable,
        "runtime_python": get_runtime_python(),
    }


@app.get("/api/train/records")
async def get_train_records():
    records = load_train_records()
    config = load_config()
    log_dir = Path(config.get("logs_dir") or (get_configured_algorithm_root() / "logs"))

    if log_dir.exists():
        for dataset_dir in log_dir.iterdir():
            if not dataset_dir.is_dir():
                continue
            for run_dir in dataset_dir.iterdir():
                if not (run_dir.is_dir() and run_dir.name.startswith("run_")):
                    continue
                run_id = f"{dataset_dir.name}/{run_dir.name}"
                if any(record.get("run_id") == run_id for record in records):
                    continue

                config_file = run_dir / "config.json"
                config_data = {}
                if config_file.exists():
                    with open(config_file, "r", encoding="utf-8") as file:
                        config_data = json.load(file)

                records.append(
                    {
                        "run_id": run_id,
                        "name": f"{dataset_dir.name} - {run_dir.name}",
                        "dataset": dataset_dir.name,
                        "run": run_dir.name,
                        "path": str(run_dir),
                        "created": datetime.fromtimestamp(run_dir.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
                        "config": config_data,
                        "source": "auto",
                    }
                )

    records.sort(key=lambda item: item.get("created", ""), reverse=True)
    return records


@app.post("/api/train/records")
async def add_train_record(record: dict):
    records = load_train_records()
    records.append(record)
    save_train_records(records)
    return {"status": "success"}


if __name__ == "__main__":
    import uvicorn

    print(f"算法项目路径: {ALGORITHM_ROOT}")
    print(f"Python路径: {sys.executable}")
    print(f"训练/测试解释器: {get_runtime_python()}")
    print("启动 API 服务: http://localhost:8000")
    print("API 文档: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000)
