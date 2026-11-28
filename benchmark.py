import argparse
import csv
import time
import cv2
from attendance_core import (
    MATCH_THRESHOLD,
    REVIEW_THRESHOLD,
    load_reference_encodings,
    process_frame,
)


def evaluate(manifest_path, references_dir, scale):
    known_encodings, known_ids = load_reference_encodings(references_dir, use_cache=False)

    tp = fp = fn = tn = 0
    latencies_ms = []

    with open(manifest_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            img_path = row["image_path"]
            expected_id = row["expected_id"].strip()
            frame = cv2.imread(img_path)
            if frame is None:
                continue

            t0 = time.perf_counter()
            results = process_frame(
                frame,
                known_encodings,
                known_ids,
                scale=scale,
                match_threshold=MATCH_THRESHOLD,
                review_threshold=REVIEW_THRESHOLD,
            )
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)

            predicted_id = "Unknown"
            for res in results:
                if res["status"] == "match":
                    predicted_id = res["student_id"]
                    break

            if expected_id == "Unknown":
                if predicted_id == "Unknown":
                    tn += 1
                else:
                    fp += 1
            else:
                if predicted_id == expected_id:
                    tp += 1
                elif predicted_id == "Unknown":
                    fn += 1
                else:
                    fp += 1

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    fmr = fp / (fp + tn) if (fp + tn) else 0.0
    avg_ms = sum(latencies_ms) / len(latencies_ms) if latencies_ms else 0.0
    return precision, recall, fmr, avg_ms


def main():
    parser = argparse.ArgumentParser(description="Benchmark face recognition accuracy and latency.")
    parser.add_argument("--manifest", required=True, help="CSV with columns: image_path,expected_id")
    parser.add_argument("--references", default="student_images", help="Reference images directory")
    args = parser.parse_args()

    for scale in (1.0, 0.5):
        precision, recall, fmr, avg_ms = evaluate(args.manifest, args.references, scale)
        print(
            f"scale={scale:.1f}x | Precision={precision:.3f} | Recall={recall:.3f} "
            f"| FMR={fmr:.3f} | Latency={avg_ms:.1f} ms/frame"
        )


if __name__ == "__main__":
    main()
