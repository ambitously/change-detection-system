import argparse
from pathlib import Path

import cv2
import numpy as np


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def load_names(dataset_path: Path, split: str) -> list[str]:
    if split == "full":
        label_dir = dataset_path / "label"
        return sorted(path.stem for path in label_dir.iterdir() if path.suffix.lower() in IMAGE_EXTENSIONS)

    split_file = dataset_path / "list" / f"{split}.txt"
    if split_file.exists():
        with open(split_file, "r", encoding="utf-8") as file:
            return [Path(line.strip()).stem for line in file if line.strip()]

    return []


def load_gray_image(base_dir: Path, core_name: str):
    for ext in (".png", ".jpg", ".jpeg"):
        path = base_dir / f"{core_name}{ext}"
        if path.exists():
            return cv2.imread(str(path), cv2.IMREAD_GRAYSCALE), path
    return None, None


def main():
    parser = argparse.ArgumentParser(description="Generate TP/TN/FP/FN difference images.")
    parser.add_argument("--dataset_path", required=True, type=str)
    parser.add_argument("--pred_dir", required=True, type=str)
    parser.add_argument("--output_dir", required=True, type=str)
    parser.add_argument("--split", default="test", type=str)
    args = parser.parse_args()

    dataset_path = Path(args.dataset_path)
    pred_dir = Path(args.pred_dir)
    label_dir = dataset_path / "label"
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    names = load_names(dataset_path, args.split)
    if not names:
        names = sorted(path.stem for path in pred_dir.iterdir() if path.suffix.lower() in IMAGE_EXTENSIONS)

    generated = 0
    print("Start generating difference images...")
    for core_name in names:
        pred, pred_path = load_gray_image(pred_dir, core_name)
        label, _ = load_gray_image(label_dir, core_name)
        if pred is None or label is None:
            continue

        _, pred = cv2.threshold(pred, 127, 255, cv2.THRESH_BINARY)
        _, label = cv2.threshold(label, 127, 255, cv2.THRESH_BINARY)

        color_img = np.zeros((pred.shape[0], pred.shape[1], 3), dtype=np.uint8)
        color_img[(pred == 255) & (label == 255)] = [255, 255, 255]
        color_img[(pred == 255) & (label == 0)] = [0, 0, 255]
        color_img[(pred == 0) & (label == 255)] = [0, 255, 0]

        save_name = pred_path.name if pred_path else f"{core_name}.png"
        cv2.imwrite(str(output_dir / save_name), color_img)
        generated += 1

    print(f"Difference images generated: {generated}")


if __name__ == "__main__":
    main()
