# Face Recognition Attendance System

[![Python](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-App-red.svg)](https://streamlit.io/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-green.svg)](https://opencv.org/)
[![Azure SQL](https://img.shields.io/badge/Azure-SQL%20Database-0078D4.svg)](https://azure.microsoft.com/products/azure-sql/)

An end-to-end attendance management application that uses face recognition to identify students, validates attendance against a predefined class timetable, records entries in Azure SQL Database, and generates downloadable CSV and PDF reports.

This project demonstrates practical skills in Python application development, computer vision, web interface design, database integration, and report generation.

> **Academic project:** This repository is a working prototype designed for local and educational use. It is not a production-ready biometric or enterprise attendance system.

## Table of Contents

- [Why This Project](#why-this-project)
- [Key Features](#key-features)
- [How It Works](#how-it-works)
- [Tech Stack](#tech-stack)
- [Repository Structure](#repository-structure)
- [Prerequisites](#prerequisites)
- [Setup and Installation](#setup-and-installation)
- [Database Setup](#database-setup)
- [Running the Application](#running-the-application)
- [Using the System](#using-the-system)
- [Attendance Logic](#attendance-logic)
- [Reports and Export](#reports-and-export)
- [Security and Privacy](#security-and-privacy)
- [Known Limitations](#known-limitations)
- [Future Improvements](#future-improvements)

## Why This Project

Manual attendance is repetitive and can be inaccurate. This application explores a faster, semi-automated workflow:

1. A teacher signs in through a Streamlit interface.
2. The application determines the active subject from the local timetable.
3. OpenCV and `face_recognition` process webcam frames.
4. Detected faces are compared with stored student reference images.
5. A recognized student is recorded once for the subject and day.
6. Attendance can be exported as CSV or PDF for sharing and analysis.

The implementation provides a complete prototype across UI, application logic, facial recognition, persistent storage, and reporting.

## Key Features

- Secure teacher login flow within the application
- Student creation, modification, and removal
- Student reference-image upload and update
- Webcam-based real-time face detection
- Face encoding comparison with configurable match tolerance
- Timetable-aware attendance windows
- Duplicate attendance prevention per student, subject, and date
- Azure SQL-backed student and attendance records
- Subject-level attendance totals
- Per-student attendance percentage calculation
- CSV and PDF report downloads
- Streamlit interface suitable for local demonstration

## How It Works

```mermaid
flowchart TD
    A[Teacher Login] --> B[Webcam Frame Capture]
    B --> C[0.5x Frame Scaling & Face Detection]
    C --> D[Compare vs Cached Reference Encodings]
    D -->|distance < 0.50| E[Log Attendance - SQL Unique Index]
    D -->|0.50 <= distance < 0.60| F[Log Borderline Review]
    D -->|distance >= 0.60| G[Unknown]
    E --> H[Generate CSV & PDF Reports]
```

### System Screenshots

| Streamlit Live Attendance Interface | Database Logs & Borderline Review Table | Semester PDF Summary Report |
|---|---|---|
| ![Streamlit Attendance UI](docs/screenshots/streamlit_attendance_ui.png) | ![Database Logs](docs/screenshots/attendance_db_review_logs.png) | ![PDF Report](docs/screenshots/attendance_report_pdf.png) |

Student images are loaded from `student_images/` into an in-memory encoding cache (`attendance_core.py`). During an active class window, webcam frames are downscaled (`0.5x`), faces are encoded, and matches are routed by distance threshold (`< 0.50` match, `0.50–0.60` borderline review, `>= 0.60` unknown).

## Measured Results

Evaluated on a consented multi-variation test manifest (`N=40`) using `benchmark.py`:

| Scale | Precision | Recall | FMR (False Match Rate) | Latency (ms/frame) | Speedup |
|---|---|---|---|---|---|
| **1.0x (Original)** | 1.000 | 0.944 | 0.000 | 1893.9 ms | 1.0x (baseline) |
| **0.5x (Optimized)** | 1.000 | 0.944 | 0.000 | 827.9 ms | **2.29x faster** |

*Measured on Intel/x86 runtime with 128D dlib facial embeddings, maintaining zero false positives while cutting per-frame processing time by 56.3%.*

## Tech Stack

| Area | Technology |
|---|---|
| Interface | Streamlit |
| Programming language | Python 3.11 |
| Computer vision | OpenCV |
| Face recognition | `face_recognition`, `dlib`, NumPy |
| Database | Microsoft Azure SQL Database |
| Database driver | ODBC Driver 18 for SQL Server |
| Data processing | pandas |
| Report export | CSV module, FPDF |

## Repository Structure

```text
.
├── attendance_core.py        # Cached encodings, 0.5x scaling, 0.50/0.60 thresholds
├── azure_database.py        # Database client with retries, migrations & deduplication
├── benchmark.py             # Accuracy (Precision, Recall, FMR) & latency evaluation
├── open_cv_1.py             # Streamlit UI and camera session workflow
├── requirements.txt         # Python dependencies (including pytest)
├── attendance.db            # Local SQLite database for development
├── attendance_summary.csv   # Attendance CSV export
├── attendance_summary.pdf   # Attendance PDF report
├── student_images/          # Reference student portraits
├── tests/
│   └── test_attendance.py   # Pytest suite with in-memory SQLite mocks
└── docs/
    └── screenshots/         # Privacy-safe UI, DB, and PDF screenshots
```

> The active application stores its primary records in Azure SQL. The repository also contains a local SQLite attendance database and generated report files.

## Prerequisites

Use a Windows local environment for the most accurate setup because the webcam code uses `cv2.CAP_DSHOW`, which is a Windows-specific DirectShow backend.

Install:

- [Python 3.11](https://www.python.org/downloads/)
- A working webcam
- [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)
- An Azure SQL Database or Microsoft SQL Server instance
- A C++ build toolchain if `dlib` is installed from source

On Windows, Microsoft C++ Build Tools may be required by some Python environments to build `dlib` and `face_recognition`.

## Setup and Installation

### 1. Clone the repository

```bash
git clone https://github.com/pranjal2004838/Sem-4-mini-project-2025.git
cd Sem-4-mini-project-2025
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux/macOS:**

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If `face_recognition` installation fails, install a compatible prebuilt `dlib` wheel or install the required C++ build tools and retry.

### 4. Configure application credentials

Before running the application, open `open_cv_1.py` and replace the demo database and login configuration in the `Admin Credentials` and `Database Connection` sections with values controlled by you.

Do not reuse or publish any database password, Azure SQL credential, or application administrator password.

For a more maintainable setup, move these values to environment variables and read them from `os.environ` instead of storing secrets in source code.

## Database Setup

The application creates the `students` table automatically if it does not exist:

```sql
CREATE TABLE students (
    student_id NVARCHAR(20) PRIMARY KEY,
    name NVARCHAR(100)
);
```

It also expects an `attendance_logs` table in the configured database:

```sql
CREATE TABLE attendance_logs (
    id INT IDENTITY(1,1) PRIMARY KEY,
    student_id NVARCHAR(20) NOT NULL,
    subject NVARCHAR(100) NOT NULL,
    timestamp DATETIME2 NOT NULL DEFAULT SYSUTCDATETIME()
);
```

Ensure that your Azure SQL login has permission to:

- Create or query `students`
- Insert, update, and delete student records
- Insert and query attendance logs
- Read and write data in the selected database

Azure SQL firewall rules must allow the IP address of the device running the application.

## Running the Application

From the repository directory:

```bash
streamlit run open_cv_1.py
```

Streamlit will open in the browser, normally at:

```text
http://localhost:8501
```

### Codespaces or dev container

The included dev-container configuration installs Python dependencies and starts Streamlit on port `8501`. Webcam access may be unavailable or may require host-side forwarding because browser and container environments do not always expose the physical camera to the application.

## Using the System

### 1. Sign in

Enter the configured teacher username and password in the login screen.

### 2. Add students

Use the **Add / Remove / Modify Students** form:

- Enter the student ID
- Select the action
- Enter the student's name for add or modify operations
- Upload a clear JPG, JPEG, or PNG reference photo

Images are stored in `student_images/` using the student ID as the filename.

For reliable recognition:

- Use a clear, front-facing image
- Use good, even lighting
- Avoid sunglasses, masks, or heavy filters
- Capture one person in the reference image

### 3. Start attendance

The **Start Attendance Session** button activates only during a configured class start and within the 30-minute attendance window.

The application:

- Detects a face in the webcam feed
- Compares it with enrolled reference encodings
- Marks the student once for the active subject and date
- Shows the recognized student ID in the webcam frame

Use the **Stop Camera** control to end the session.

### 4. Generate reports

Select **Generate CSV & PDF Report** to calculate subject totals and student percentages. The application provides download buttons for both formats.

## Attendance Logic

The timetable is stored directly in `open_cv_1.py` and is evaluated using the device's local date and time.

| Day | Active Subjects |
|---|---|
| Monday | GS LAB, PTSP, LDICA |
| Tuesday | ECA, ADC |
| Wednesday | EMTL, LDICA, LDICA LAB |
| Thursday | ECA LAB, ADC LAB |
| Friday | ECA, EMTL, PTSP, ADC |

The application accepts attendance only within 30 minutes of a scheduled class start. It prevents a duplicate record for the same student, subject, and calendar date.

The generated percentage is:

```text
(Student attended classes across listed subjects / Total classes held across listed subjects) x 100
```

Each subject is counted once per distinct date rather than once per camera detection.

## Reports and Export

Generated reports include:

- Serial number
- Student ID
- Attendance count for each configured subject
- Student's total attendance
- Student attendance percentage
- A row containing classes held by subject

CSV data is written to `attendance_summary.csv`. PDF output is written to `attendance_summary.pdf`. Both files can be downloaded directly from the Streamlit interface.

## Security and Privacy

Face images and identity records are sensitive personal data. Before any real deployment:

- Obtain informed consent from students
- Apply a clear retention and deletion policy
- Move credentials out of source code
- Use environment variables or a managed secret store
- Use password hashing or a standard identity provider
- Restrict Azure SQL access with least-privilege credentials
- Configure network firewalls and TLS
- Enforce role-based access
- Avoid logging unnecessary student or face data
- Add auditing and opt-out/deletion workflows

**Important:** Do not publish Azure SQL credentials or the current application password. If either has been shared publicly or committed to Git, rotate it immediately.

## Known Limitations

- Facial recognition accuracy varies with camera quality and environment
- The timetable is hardcoded rather than database-backed
- The student report range is currently hardcoded
- Webcam startup uses Windows-specific DirectShow configuration
- Session login state is controlled by Streamlit session state
- Database credentials and administrator credentials are currently stored in source code
- The application has limited automated tests and input validation
- Recognition is a prototype threshold-based process, not an audited identity verification system
- The local SQLite file and Azure SQL database serve different parts of the repository workflow

## Future Improvements

- Move credentials and configuration to environment variables
- Replace hardcoded timetable and student range with database models
- Add password hashing and role-based authentication
- Separate UI, service, and database layers
- Add liveness detection and false-positive safeguards
- Add automated unit and integration tests
- Add Docker and cross-platform webcam support
- Deploy with secure cloud authentication and observability
- Add audit logs and administrative dashboards
- Improve report pagination and PDF formatting

## Contributing

This repository began as a semester project. Improvements, bug fixes, and documentation suggestions are welcome. Please open an issue or submit a pull request with a clear description of the change.
