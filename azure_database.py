import time
from datetime import date


class DatabaseClient:
    """Simple database wrapper supporting Azure SQL (pyodbc) and SQLite."""

    def __init__(self, conn, is_sqlite=False):
        self.conn = conn
        self.is_sqlite = is_sqlite
        self.cursor = conn.cursor()

    @classmethod
    def connect_with_retry(cls, connect_fn, max_retries=3, base_delay=1.0):
        """Connect using connect_fn with simple exponential backoff."""
        last_error = None
        for attempt in range(max_retries):
            try:
                conn = connect_fn()
                return cls(conn, is_sqlite=False)
            except Exception as exc:
                last_error = exc
                if attempt < max_retries - 1:
                    time.sleep(base_delay * (2 ** attempt))
        raise last_error

    def migrate(self):
        """Create tables and unique deduplication index if they do not exist."""
        if self.is_sqlite:
            self.cursor.executescript(
                """
                CREATE TABLE IF NOT EXISTS students (
                    student_id TEXT PRIMARY KEY,
                    name TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS attendance_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    attendance_date TEXT NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                CREATE UNIQUE INDEX IF NOT EXISTS UX_attendance_student_subject_date
                ON attendance_logs (student_id, subject, attendance_date);
                CREATE TABLE IF NOT EXISTS attendance_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    student_id TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    distance REAL NOT NULL,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            self.conn.commit()
            return

        self.cursor.execute(
            """
            IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'students')
            CREATE TABLE students (
                student_id NVARCHAR(20) PRIMARY KEY,
                name NVARCHAR(100)
            )
            """
        )
        self.cursor.execute(
            """
            IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'attendance_logs')
            CREATE TABLE attendance_logs (
                id INT IDENTITY(1,1) PRIMARY KEY,
                student_id NVARCHAR(20) NOT NULL,
                subject NVARCHAR(50) NOT NULL,
                attendance_date DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
                timestamp DATETIME NOT NULL DEFAULT GETDATE()
            )
            """
        )
        self.cursor.execute(
            """
            IF NOT EXISTS (
                SELECT * FROM sys.indexes
                WHERE name = 'UX_attendance_student_subject_date'
            )
            CREATE UNIQUE INDEX UX_attendance_student_subject_date
            ON attendance_logs (student_id, subject, attendance_date)
            """
        )
        self.cursor.execute(
            """
            IF NOT EXISTS (SELECT * FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME = 'attendance_reviews')
            CREATE TABLE attendance_reviews (
                id INT IDENTITY(1,1) PRIMARY KEY,
                student_id NVARCHAR(20) NOT NULL,
                subject NVARCHAR(50) NOT NULL,
                distance FLOAT NOT NULL,
                timestamp DATETIME NOT NULL DEFAULT GETDATE()
            )
            """
        )
        self.conn.commit()

    def log_attendance(self, student_id, subject, attendance_date=None):
        """Insert a unique attendance record; returns True if inserted, False if duplicate."""
        day_str = (attendance_date or date.today()).isoformat()
        try:
            self.cursor.execute(
                "INSERT INTO attendance_logs (student_id, subject, attendance_date) VALUES (?, ?, ?)",
                (student_id, subject, day_str),
            )
            self.conn.commit()
            return True
        except Exception as exc:
            # Unique index violation -> already marked for this student, subject, and date
            msg = str(exc).lower()
            if "unique" in msg or "duplicate" in msg or "2601" in msg or "2627" in msg:
                self.conn.rollback()
                return False
            raise

    def log_review(self, student_id, subject, distance):
        """Record a borderline match (0.50 <= distance < 0.60) for manual review."""
        self.cursor.execute(
            "INSERT INTO attendance_reviews (student_id, subject, distance) VALUES (?, ?, ?)",
            (student_id, subject, float(distance)),
        )
        self.conn.commit()
