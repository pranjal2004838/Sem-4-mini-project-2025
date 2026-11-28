import sqlite3
from datetime import datetime, date
import numpy as np

import attendance_core
from azure_database import DatabaseClient


def test_sqlite_migrations_and_deduplication():
    conn = sqlite3.connect(":memory:")
    db = DatabaseClient(conn, is_sqlite=True)
    db.migrate()

    today = date(2026, 11, 28)
    assert db.log_attendance("401", "PTSP", attendance_date=today) is True
    # Second insert for same student, subject, and date should be deduplicated
    assert db.log_attendance("401", "PTSP", attendance_date=today) is False
    # Different subject on same day is allowed
    assert db.log_attendance("401", "EMTL", attendance_date=today) is True


def test_borderline_review_logging():
    conn = sqlite3.connect(":memory:")
    db = DatabaseClient(conn, is_sqlite=True)
    db.migrate()

    db.log_review("402", "ADC", 0.55)
    rows = conn.execute("SELECT student_id, subject, distance FROM attendance_reviews").fetchall()
    assert len(rows) == 1
    assert rows[0][0] == "402"
    assert rows[0][1] == "ADC"
    assert abs(rows[0][2] - 0.55) < 1e-6


def test_match_face_thresholds():
    known_encodings = [np.zeros(128), np.ones(128)]
    known_ids = ["401", "402"]

    # Exact match -> distance 0.0 < 0.50
    status, sid, dist = attendance_core.match_face(np.zeros(128), known_encodings, known_ids)
    assert status == "match"
    assert sid == "401"
    assert dist < 0.50

    # Far vector -> unknown
    status, sid, _ = attendance_core.match_face(np.full(128, 5.0), known_encodings, known_ids)
    assert status == "unknown"
    assert sid == "Unknown"


def test_get_active_subject_window():
    # Monday 08:20 is within 30 min of 08:15 GS LAB start
    monday_active = datetime(2026, 11, 30, 8, 20)
    assert attendance_core.get_active_subject(now=monday_active) == "GS LAB"

    # Monday 09:00 is outside the 30-min window
    monday_closed = datetime(2026, 11, 30, 9, 0)
    assert attendance_core.get_active_subject(now=monday_closed) is None
