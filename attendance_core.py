import os
from datetime import datetime, time, timedelta
import cv2
import face_recognition
import numpy as np

MATCH_THRESHOLD = 0.50
REVIEW_THRESHOLD = 0.60
DEFAULT_FRAME_SCALE = 0.5

SCHEDULE = {
    "Monday": [
        (time(8, 15), time(9, 30), "GS LAB"),
        (time(13, 45), time(15, 15), "PTSP"),
        (time(15, 15), time(16, 45), "LDICA"),
    ],
    "Tuesday": [
        (time(8, 15), time(9, 0), "ECA"),
        (time(11, 0), time(12, 30), "ADC"),
    ],
    "Wednesday": [
        (time(9, 30), time(11, 0), "EMTL"),
        (time(11, 0), time(12, 30), "LDICA"),
        (time(13, 45), time(15, 45), "LDICA LAB"),
    ],
    "Thursday": [
        (time(9, 30), time(11, 30), "ECA LAB"),
        (time(13, 45), time(15, 45), "ADC LAB"),
    ],
    "Friday": [
        (time(9, 30), time(11, 0), "ECA"),
        (time(11, 0), time(12, 30), "EMTL"),
        (time(13, 45), time(15, 15), "PTSP"),
        (time(17, 15), time(18, 45), "ADC"),
    ],
}

# In-memory cache: {image_folder: (known_encodings, known_ids)}
_ENCODING_CACHE = {}


def get_active_subject(now=None, window_minutes=30):
    """Return the active subject name for the current time, or None."""
    now = now or datetime.now()
    today = now.strftime("%A")
    current_time = now.time()

    for start, _end, subject in SCHEDULE.get(today, []):
        window_end = (datetime.combine(now.date(), start) + timedelta(minutes=window_minutes)).time()
        if start <= current_time <= window_end:
            return subject
    return None


def load_reference_encodings(image_folder="student_images", use_cache=True):
    """Load and cache face encodings from student_images/."""
    if use_cache and image_folder in _ENCODING_CACHE:
        return _ENCODING_CACHE[image_folder]

    known_encodings = []
    known_ids = []
    if not os.path.isdir(image_folder):
        return known_encodings, known_ids

    for img_name in sorted(os.listdir(image_folder)):
        if not img_name.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        student_id = os.path.splitext(img_name)[0]
        img_path = os.path.join(image_folder, img_name)
        img = face_recognition.load_image_file(img_path)
        encodings = face_recognition.face_encodings(img)
        if encodings:
            known_encodings.append(encodings[0])
            known_ids.append(student_id)

    if use_cache:
        _ENCODING_CACHE[image_folder] = (known_encodings, known_ids)
    return known_encodings, known_ids


def clear_encoding_cache():
    """Clear the in-memory reference encoding cache."""
    _ENCODING_CACHE.clear()


def match_face(
    encoding,
    known_encodings,
    known_ids,
    match_threshold=MATCH_THRESHOLD,
    review_threshold=REVIEW_THRESHOLD,
):
    """Classify a face encoding as 'match', 'review', or 'unknown'."""
    if not known_encodings:
        return "unknown", "Unknown", None

    distances = face_recognition.face_distance(known_encodings, encoding)
    best_idx = int(np.argmin(distances))
    best_distance = float(distances[best_idx])
    candidate_id = known_ids[best_idx]

    if best_distance < match_threshold:
        return "match", candidate_id, best_distance
    if best_distance < review_threshold:
        return "review", candidate_id, best_distance
    return "unknown", "Unknown", best_distance


def process_frame(
    frame,
    known_encodings,
    known_ids,
    scale=DEFAULT_FRAME_SCALE,
    match_threshold=MATCH_THRESHOLD,
    review_threshold=REVIEW_THRESHOLD,
):
    """Detect and classify faces in a BGR frame using optional downscaling."""
    if scale != 1.0:
        small_frame = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
    else:
        small_frame = frame

    rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
    locations = face_recognition.face_locations(rgb_frame)
    encodings = face_recognition.face_encodings(rgb_frame, locations)

    inv_scale = 1.0 / scale if scale != 1.0 else 1.0
    results = []
    for (top, right, bottom, left), enc in zip(locations, encodings):
        status, student_id, distance = match_face(
            enc,
            known_encodings,
            known_ids,
            match_threshold=match_threshold,
            review_threshold=review_threshold,
        )
        box = (
            int(top * inv_scale),
            int(right * inv_scale),
            int(bottom * inv_scale),
            int(left * inv_scale),
        )
        results.append(
            {
                "box": box,
                "status": status,
                "student_id": student_id,
                "distance": distance,
            }
        )
    return results
