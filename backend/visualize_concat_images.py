import argparse
from pathlib import Path

import cv2
import numpy as np


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg"}


def load_names(dataset_path: Path, diff_dir: Path, split: str) -> list[str]:
    if split != "full":
        split_file = dataset_path / "list" / f"{split}.txt"
        if split_file.exists():
            with open(split_file, "r", encoding="utf-8") as file:
                return [Path(line.strip()).stem for line in file if line.strip()]

    return sorted(path.stem for path in diff_dir.iterdir() if path.suffix.lower() in IMAGE_EXTENSIONS)


def load_img(base_dir: Path, core_name: str, is_gray_to_bgr: bool = False):
    for ext in (".png", ".jpg", ".jpeg"):
        path = base_dir / f"{core_name}{ext}"
        if path.exists():
            if is_gray_to_bgr:
                img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
                if img is None:
                    return None
                return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
            return cv2.imread(str(path), cv2.IMREAD_COLOR)
    return None


def load_diff_img(base_dir: Path, core_name: str):
    for ext in (".png", ".jpg", ".jpeg"):
        path = base_dir / f"{core_name}{ext}"
        if path.exists():
            return cv2.imread(str(path), cv2.IMREAD_COLOR)
    return None


def put_centered_text(canvas, text, center_x, y, font, font_scale, font_thickness, color=(255, 255, 255)):
    (tw, _), _ = cv2.getTextSize(text, font, font_scale, font_thickness)
    cv2.putText(canvas, text, (int(center_x - tw / 2), y), font, font_scale, color, font_thickness)


def main():
    parser = argparse.ArgumentParser(description="Concatenate A/B/label/pred/diff images into one board.")
    parser.add_argument("--dataset_path", required=True, type=str)
    parser.add_argument("--pred_dir", required=True, type=str)
    parser.add_argument("--diff_dir", required=True, type=str)
    parser.add_argument("--output_dir", required=True, type=str)
    parser.add_argument("--gap", default=20, type=int)
    parser.add_argument("--split", default="test", type=str)
    args = parser.parse_args()

    dataset_path = Path(args.dataset_path)
    dir_a = dataset_path / "A"
    dir_b = dataset_path / "B"
    dir_label = dataset_path / "label"
    dir_pred = Path(args.pred_dir)
    dir_diff = Path(args.diff_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    font = cv2.FONT_HERSHEY_SIMPLEX
    font_scale = 0.8
    font_thickness = 2
    header_h = 60
    footer_h = 60
    gap = max(0, args.gap)

    names = load_names(dataset_path, dir_diff, args.split)
    generated = 0
    print("Start generating concatenated images...")
    for core_name in names:
        img_a = load_img(dir_a, core_name)
        img_b = load_img(dir_b, core_name)
        img_label = load_img(dir_label, core_name, is_gray_to_bgr=True)
        img_pred = load_img(dir_pred, core_name, is_gray_to_bgr=True)
        img_diff = load_diff_img(dir_diff, core_name)

        if img_a is None or img_b is None or img_label is None or img_pred is None or img_diff is None:
            continue

        h, w = img_diff.shape[:2]
        img_a = cv2.resize(img_a, (w, h))
        img_b = cv2.resize(img_b, (w, h))
        img_label = cv2.resize(img_label, (w, h))
        img_pred = cv2.resize(img_pred, (w, h))

        pad = np.zeros((h, gap, 3), dtype=np.uint8)
        concat_img = np.hstack((img_a, pad, img_b, pad, img_label, pad, img_pred, pad, img_diff))
        total_w = concat_img.shape[1]

        header = np.zeros((header_h, total_w, 3), dtype=np.uint8)
        centers = [w / 2 + i * (w + gap) for i in range(5)]
        titles = ["Time A", "Time B", "Label", "Raw Predict", "Evaluation"]
        for center_x, title in zip(centers, titles):
            put_centered_text(header, title, center_x, 40, font, font_scale, font_thickness)

        footer = np.zeros((footer_h, total_w, 3), dtype=np.uint8)
        legends = [
            ("White: TP (Correct)", total_w * 0.125, (255, 255, 255)),
            ("Black: TN (Background)", total_w * 0.375, (180, 180, 180)),
            ("Red: FP (False Alarm)", total_w * 0.625, (0, 0, 255)),
            ("Green: FN (Missed)", total_w * 0.875, (0, 255, 0)),
        ]
        for text, center_x, color in legends:
            put_centered_text(footer, text, center_x, 35, font, font_scale, font_thickness, color)

        final_img = np.vstack((header, concat_img, footer))
        cv2.imwrite(str(output_dir / f"{core_name}_result.png"), final_img)
        generated += 1

    print(f"Concatenated images generated: {generated}")


if __name__ == "__main__":
    main()
