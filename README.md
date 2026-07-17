# DART Intelligence v2

DART Intelligence v2 is an enterprise-grade Decision Support System (DSS) developed for the **Dar Rapid Transit (DART)** network in Dar es Salaam, Tanzania. The platform transforms raw boarding transactions into actionable management insights, operational alerts, and demand forecasts using advanced data analytics and machine learning.

---

# Project Overview

The DART Intelligence v2 platform serves as a central hub for transit planners, station supervisors, and executive management. It provides end-to-end support for:
- **Passenger Analytics**: Multi-dimensional analysis of boarding telemetry, scheduling profiles, and passenger category distributions.
- **Executive Dashboard**: A consolidated, high-level overview of core system KPIs, operational anomalies, and projected demand trends.
- **Smart Card Monitoring**: Auditing contactless smart card transactions to identify revenue leakage, validator performance issues, and fare evasion.
- **Operational Detection**: Automatically flagging duplicate taps and system abuse events.
- **Executive Reporting**: Generating professional printable management reports, Excel spreadsheets, and raw CSV files.
- **Passenger Demand Forecasting**: Projecting upcoming passenger spikes using predictive machine learning models.
- **Dataset Management**: Maintaining a persistent, multi-dataset history archive.
- **Decision Support**: Synthesizing metrics into clear, text-based operational recommendations.

---

# Business Objectives

- **Monitor Passenger Movements**: Track boarding activities and transit volumes across stations and corridors to optimize fleet distribution.
- **Detect Probable Smart Card Sharing**: Identify cases of ticket duplication and fare evasion using a hybrid rule-machine learning engine.
- **Support Operational Decision Making**: Provide dispatch supervisors with automated scheduling recommendations based on active grid metrics.
- **Forecast Passenger Demand**: Predict passenger spikes 7 days in advance to mitigate platform bottlenecks.
- **Improve Executive Reporting**: Simplify reporting workflows by compiling summaries, recommendations, and statistics into one-click PDF, Excel, and CSV downloads.
- **Provide Management Insights**: Convert technical database telemetry into simple, plain-text operational recommendations.

---

# Implemented Features

### Authentication
- Role-based access control (RBAC) supporting Administrator, Operations Manager, and Data Analyst roles.
- Dynamic password verification against `user_directory.json` with status check validation (`Active` accounts only; `Pending` and `Disabled` accounts are blocked).
- Automatic login tracking with `last_login` and `last_login_date` updates in storage.

### Executive Dashboard
- Consolidated KPIs: Passenger Totals, Revenue, Smart Card share, Busiest Station, Busiest Route.
- Operational warning cards for active anomalies.
- Real-time area chart of revenue inflow over time.
- Interactive bus terminal nodes mapping traffic volumes.

### Passenger Analysis
- **Passenger Trends**: Weekly distributions and average hourly boardings density.
- **Travel Period Distribution**: Interactive transactions distribution across Morning Peak, Mid-Day, Evening Peak, and Night Peak.
- **Passenger Categories**: Demographics splits (Ordinary vs Student) and ticketing method splits (Smart Card vs Single-Ride QR).
- **Station Comparison**: Side-by-side average hourly boardings comparison between selected terminals.
- **Route Comparison**: Interactive time-series line comparison tracking route passenger distributions.
- **Future Passenger Demand**: 7-day projected passenger demand forecast chart.
- **Operational Insights**: Textual analysis of smart card shares, revenue trends, and travel peak schedules.
- **Non-Cardholder Detection**: Audit lists of flagged card-sharing and ticketing anomalies.

### Data Import & Validation
- Standard Excel template downloads.
- Column mapping parser with auto-suggestions.
- Guided cleaning workflow: one-click deduplication and missing value imputation.

### Dataset Management
- **Persistent Storage**: Uploaded datasets are stored in `data/datasets/` and persist across user sessions and system restarts.
- **Dataset Registry**: Metadata tracking in `registry.json` including ID, Name, Record Count, Import Date, Operator, active status, and prediction status (`Pending`, `Completed`, `Failed`).
- **Management UI**: Dynamic list table showing import history with buttons to **Activate**, **View Summary**, **Download**, and **Delete** (requires confirmation).
- **Enterprise Dataset IDs**: Structured identifiers formatted as `DSYYYYMMDD_NNN` (e.g., `DS20260709_001`).

### Operational Detection
- **Smart Card Reuse Detection**: Flags duplicate card taps occurring within a configurable reuse window (default: 5 minutes).
- **Random Forest Prediction**: Backend scikit-learn classifiers predicting anomaly probabilities.
- **Case Management**: Automatically logs suspicious events as cases with status workflows: `Pending Review`, `Under Investigation`, `Verified`, `False Alarm`, and `Resolved`.

### Executive Reporting Center
- Fully formatted PDF report export featuring DART branding, reporting metadata, Executive Summary, KPI sheets, and operational recommendations.
- ZIP package exports containing CSV details and Excel summaries.

---

# Functional Requirements

- **FR-1**: User authentication with email, password, account status check, and login timestamp updates.
- **FR-2**: Ingestion of passenger transaction logs via Excel/CSV file upload using standardized template schemas.
- **FR-3**: Automated cleaning during file uploads, including row deduplication and forward-imputation of missing cells.
- **FR-4**: Persistent storage of imported datasets with support for multiple imports and activation history management.
- **FR-5**: Anomaly detection logic to identify card reuse events occurring within a 5-minute interval.
- **FR-6**: Backend risk analysis using a trained Random Forest model.
- **FR-7**: Anomaly case logging and lifecycle management (status updates and review workflows).
- **FR-8**: 7-day passenger demand forecasting and demand level classification (Critical, High, Moderate, Low).
- **FR-9**: Generation and rendering of interactive charts mapping travel periods, trends, categories, and payment shares.
- **FR-10**: Exporting of reports to PDF, Excel, and CSV, and compilation of exports into ZIP archives.

---

# Non-Functional Requirements

- **Performance**: Dashboard panels, maps, and charts must render within `2.0 seconds` after dataset activation or filter updates.
- **Reliability**: Graceful fallback to local mock services or clean empty states if database connections fail.
- **Maintainability**: Strict split of business services (`backend/services/`) and user interface components (`frontend/components/`).
- **Scalability**: Capable of reading, validating, and performing anomaly predictions on transaction logs of up to `100,000 records`.
- **Availability**: System runs locally on any system containing standard Python 3.10+ environments.
- **Security**: Password hashing and authentication status validation prior to page shell rendering.
- **Usability**: Responsive glassmorphic layout consistent with corporate styling guidelines.
- **Responsiveness**: Charts and interface components scale across screen sizes.

---

# System Architecture

The DART Intelligence platform adopts a strictly decoupled multi-tiered architecture:
- **Presentation Layer (`frontend/`)**: Configured with Streamlit for routing and interactive controls. Features a modular layout framework comprising UI pages, templates, and styling variables injected from a unified design system stylesheet.
- **Service Layer (`backend/services/`)**: Orchestrates the domain logic, managing datasets, calculating passenger volumes, and compiling formatted PDF summaries and ZIP archives.
- **Data & Prediction Tier**: Manages persistent JSON metadata indices, CSV tables under local dataset repositories, and processes machine learning inference models. Includes database connection fallbacks ensuring system availability when remote databases are offline.

---

# System Workflow

```text
  [ CSV Upload ] 
        │
        ▼
  [ Validation ] ──► Schema & Column Mapping Checks
        │
        ▼
  [ Data Cleaning ] ──► Deduplication & Null Imputations
        │
        ▼
  [ Feature Engineering ] ──► Extracting Hours, Fares, & Time classification
        │
        ▼
  [ Persistent Dataset Storage ] ──► Registry and CSV persistence in data/datasets/
        │
        ▼
  [ Load Trained Random Forest Model ] ──► Load joblib classifier weights
        │
        ▼
  [ Prediction ] ──► Predict probability of card sharing/evasion
        │
        ▼
  [ Risk Assessment ] ──► Calculate anomaly confidence scores
        │
        ▼
  [ Business Rule Evaluation ] ──► Flag duplicates inside 5-minute reuse window
        │
        ▼
  [ Operational Alert Creation ] ──► Log event in Case Management registry
        │
        ▼
  [ Executive Dashboard ] ──► Render metrics, plots, and network maps
        │
        ▼
  [ Passenger Analysis ] ──► Render comparative profiles and trends
        │
        ▼
  [ Executive Reporting ] ──► Compile PDF and Zip exports
```

---

# Dataset Management

Datasets are managed through a persistent, versioned registry workflow:

| Feature | Description |
| :--- | :--- |
| **Persistent Storage** | Uploaded files are cleaned and stored as CSV files under `data/datasets/`. |
| **Dataset Registry** | Metadata tracking database `registry.json` recording dataset ID, name, import timestamp, imported by operator, row count, status, and prediction status. |
| **Enterprise Dataset IDs** | Automatically generated enterprise IDs formatted as `DSYYYYMMDD_NNN` (e.g., `DS20260709_001`). |
| **Dataset History & Archive** | Multiple datasets are stored in history; only one is marked `Active` while the rest are `Archived`. |
| **Dataset Activation** | Activating a dataset instantly recalibrates all charts, metrics, forecasts, and dashboards. |
| **Replace Active Dataset** | Allows replacing the current active dataset on ingestion (clearing the old active dataset files). |
| **Prediction Status** | Automatically set to `Pending`, `Completed`, or `Failed` based on background ML model runs. |
| **Dataset Download** | Compiles persistent CSV records to memory for client download. |
| **Dataset Delete** | Triggers a safety confirmation warning modal before purging files and registry metadata. |

---

# Smart Card Operational Detection

Suspicious Smart Card transactions are audited using a hybrid detection engine:
- **5-Minute Reuse Rule**: Flags duplicate taps of the same card ID at the same station within a configurable **5-minute reuse window**.
- **Random Forest Prediction**: A backend Random Forest model classifies transaction characteristics to output anomaly probabilities.
- **Risk Assessment**: Flags are classified as High, Medium, or Low risk based on probability confidence thresholds.
- **Business Rule Evaluation**: Evaluates transaction velocity and fare differences.
- **Operational Alerts**: Warnings are rendered in the dashboard and case lists.
- **Case Management**: Flagged items are logged as reviewable cases, managed through the following lifecycle statuses:
  - `Pending Review` (Initial flagged state)
  - `Under Investigation` (Assigned for verification)
  - `Verified` (Confirmed card sharing or fare evasion)
  - `False Alarm` (Validated legitimate passenger taps)
  - `Resolved` (Audit complete and action taken)

---

# Machine Learning Architecture

The Machine Learning architecture operates entirely in the system backend to keep the user interface focused on transit operations rather than statistics.
- **Hidden Metrics**: Users never interact with or view machine learning diagnostic metrics, including:
  - Accuracy
  - Precision
  - Recall
  - F1-score
  - Confusion Matrix
  - Feature Importance
- **Exposed Business Outputs**: Predictive classifier outputs are translated directly into business-oriented metrics:
  - **Operational Alerts**: Flags triggered when anomaly volumes breach safety thresholds.
  - **Risk Levels**: High, Medium, or Low anomaly risk category tags.
  - **Recommended Actions**: Actionable textual instructions recommending dispatch adjustments.
  - **Demand Forecasts**: Future passenger volume projection curves.
  - **Executive Insights**: Context-aware operational performance summaries.

---

# Executive Dashboard

The Executive Dashboard displays a consolidated view of transit operations:
- **KPI Cards**:
  - **Passenger Totals**: Total boardings counted from the active dataset.
  - **Revenue**: Fare sales calculated as passenger count times base fare (`TZS 650` for Ordinary, `TZS 200` for Student).
  - **Smart Card Usage**: Percentage share of contactless smart cards vs QR ticket taps.
  - **Busiest Station & Route**: Dynamically computed highest volume station and corridor routes.
  - **Operational Alerts**: Warning alerts triggered if high-risk anomaly counts breach safety thresholds.
- **Charts & Maps**:
  - **Revenue Inflow Chart**: Dynamic area chart mapping fare revenue over time.
  - **Terminal Maps**: Interactive vector terminal nodes mapping traffic volumes.

---

# Passenger Analysis

Provides deep analytical dashboards for transport planners:
- **Passenger Trends**: Weekly distributions and average hourly boardings density.
- **Travel Period Distribution**: Bar charts showing boarding shares across peak and off-peak periods.
- **Passenger Categories**: Pie chart showing demographic splits (Ordinary vs Student).
- **Ticketing Methods**: Pie chart graphing ticketing adoption rates (Smart Card vs Single-Ride QR).
- **Station Comparison**: Side-by-side average hourly boardings comparison between selected terminals.
- **Route Comparison**: Interactive time-series line comparison tracking route passenger distributions.
- **Future Passenger Demand**: 7-day projected passenger demand forecast chart.
- **Operational Insights**: Textual analysis of smart card shares, revenue trends, and travel peak schedules.
- **Non-Cardholder Detection**: Audit lists of flagged card-sharing and ticketing anomalies.

---

# Executive Reporting

Provides data-export and reporting services for management audits:
- **PDF Reports**: Generates a professional printable management document containing:
  - Official DART header and branding.
  - Reporting metadata and active operational filters.
  - Executive summary and aggregated metrics.
  - Formatted tables showing busiest stations, busiest routes, and ticket distributions.
  - Dynamic operational recommendations and demand forecast logs.
- **Excel Reports**: Downloads consolidated spreadsheets containing tabs for Passenger Trends, Station Rankings, and Route Performance.
- **CSV Export**: Downloads raw filtered data tables for external analysis.
- **HTML Reports**: Interactive in-app reporting view sheets.
- **Summaries & Recommendations**: Automatically compiled Executive Summary, Forecast Summary, Revenue Summary, and Operational Recommendations based on the active dataset.

---

# Technology Stack

- **Core**: Python 3.10+
- **Frontend & UI**: Streamlit (pages navigation and session management), Plotly (charts and maps), HTML5, Vanilla CSS
- **Data Engineering**: Pandas, NumPy, OpenPyXL
- **Machine Learning**: Scikit-Learn (Random Forest Classifiers), Joblib
- **Storage Layer**: JSON Persistence Registry, Local CSV Dataset Store

---

# Updated Project Structure

```text
├── config/
│   ├── constants.py            # Global branding, session keys, variables
│   ├── navigation.py           # Streamlit navigation page routing
│   └── settings.py             # Environment configurations loader
├── backend/
│   ├── authentication/
│   │   └── auth.py             # Session and authentication managers
│   ├── database/
│   │   └── connection.py       # SQL Connection Pool manager (Legacy fallback)
│   └── services/               # Core Business Logic Services (No UI code!)
│       ├── dataset_service.py  # Persistent dataset file & metadata manager
│       ├── passenger_service.py# Passenger analytics and anomaly predictors
│       ├── revenue_service.py  # Revenue summaries and fare logic
│       ├── station_service.py  # Station volumes, levels and classifications
│       ├── forecast_service.py # Passenger demand projections and ML evaluations
│       ├── report_service.py   # PDF exports and zip packages compiler
│       └── user_service.py     # User directories authentication and last_login trackers
├── frontend/
│   ├── design_system/          # Styling system tokens
│   │   ├── colors.py
│   │   ├── typography.py
│   │   ├── spacing.py
│   │   ├── icons.py
│   │   └── theme.py            # Aggregates and injects unified global styles
│   ├── components/             # Reusable UI component modules
│   │   ├── layout.py           # Common page frame, header, navigation, and sidebar
│   │   ├── notifications.py    # Info, success, and warning notification banners
│   │   ├── cards.py            # Corporate CSS card templates
│   │   ├── chart_factory.py    # Standardized Plotly chart layouts and scales
│   │   └── empty_state.py      # Fallback empty UI layouts
│   ├── assets/                 # Branding and media resources
│   │   ├── fonts/              # Typography files
│   │   ├── icons/              # Vector icons
│   │   ├── images/             # Background assets and banners
│   │   └── logos/              # Corporate DART branding files
│   └── pages/                  # Streamlit view pages
│       ├── login.py
│       ├── overview.py
│       ├── passenger_analysis.py
│       ├── reports.py
│       ├── data_import.py
│       ├── user_management.py
│       └── settings.py
├── data/
│   └── datasets/               # Persistent dataset directory (CSV & registry.json)
├── reports/
│   ├── user_directory.json     # User directory persistence database
│   └── exports/                # Export target directory
├── tests/                      # Unit testing modules
│   ├── test_dataset_service.py
│   ├── test_user_service.py
│   ├── test_passenger_service.py
│   └── ...
├── app.py                      # Streamlit application entry point
├── requirements.txt            # Package dependencies
└── README.md                   # System documentation manual
```

---

# Installation Guide

1. **Clone/Navigate to Project Directory**:
   Open a terminal and navigate to the project root directory.

2. **Virtual Environment Setup (Recommended)**:
   - **Windows**:
     ```bash
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **macOS / Linux**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install Requirements**:
   Install all dependencies listed in the requirements file:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run Application**:
   Start the application using:
   ```bash
   streamlit run app.py
   ```

---

# Configuration

To configure local variables, create a `.env` file in the project root directory:
```env
APP_ENV=development
DB_HOST=localhost
DB_PORT=5432
DB_NAME=dart_db
DB_USER=postgres
DB_PASSWORD=postgres
```
*Note: A local database is optional. If connection fails, the application switches to persistent JSON and CSV stores automatically.*

---

# Usage Guide

1. **Login**: Authenticate using your credentials (e.g. Corporate Admin: `admin@dart.co.tz` / `admin`).
2. **Import Dataset**: Navigate to **Data Import & Validation**, click "Download Dataset Template", fill in raw data, and upload the file.
3. **Validate**: Review validation results, checking for missing columns, duplicates, and null fields.
4. **Finalize Import**: Select whether to replace or archive the current active dataset, and click "Finalize Ingestion".
5. **Review Dashboard**: Go to the **Executive Dashboard** to view real-time traffic statistics, revenues, busiest hubs, and warnings.
6. **Passenger Analysis**: Open **Passenger Analysis** to review travel peaks, demographic shares, and route trends.
7. **Operational Detection**: Check the anomaly detection lists and update case review statuses.
8. **Generate Reports**: Open **Executive Reporting Center** to view recommendations and export PDF, Excel, or ZIP files.
9. **Manage Users**: Go to **User Management** to create accounts or change status roles.
10. **Logout**: Click **Logout** in the sidebar navigation to secure the session.

---

# Future Enhancements

- **PostgreSQL Integration**: Transition persistent file storage to a relational PostgreSQL database schema.
- **Real-Time DART API Integration**: Connect anomaly detectors directly to automatic fare collection gates.
- **GPS Vehicle Tracking**: Map real-time bus locations alongside passenger queues at terminals.
- **Cloud Deployment**: Deploy the dashboard to centralized cloud instances with load balancers.
- **Advanced Forecasting Models**: Implement LSTM neural networks for long-term seasonal traffic predictions.
- **Mobile Application**: Construct a native mobile application view for transit inspectors.

---

# Contributors

| Role | Name |
| :--- | :--- |
| Project Team Member | Member 1 |
| Project Team Member | Member 2 |
| Project Team Member | Member 3 |
| Project Team Member | Member 4 |
| Project Team Member | Member 5 |
| Project Supervisor | [Supervisor Name] |
| Institution | Eastern Africa Statistical Training Centre (EASTC) |
| Academic Year | 2025–2026 |

---

# Acknowledgements

The project team expresses sincere gratitude to:
- **Eastern Africa Statistical Training Centre (EASTC)** for academic resources, infrastructure, and administrative support.
- **Project Supervisor & Lecturers** for their guidance, technical assistance, and continuous advisory feedback.
- **Dar Rapid Transit (DART)** for establishing the transport domain, infrastructure framework, and transit operations that inspired this study.

---

# Citation

If this project is referenced or utilized in academic papers, publications, or research, please cite it as:

```text
DART Intelligence Project Team (2026).
DART Intelligence v2: An Enterprise Decision Support System for Passenger Analytics and Operational Monitoring.
Eastern Africa Statistical Training Centre (EASTC).
```

---

# License

This software is released under the **DART Intelligence Academic Use License (AUL)**:

1. **Academic Intent**: Developed by five students as a Final Year Project in partial fulfillment of the requirements for the award of a Bachelor of Science in Data Science at the Eastern Africa Statistical Training Centre (EASTC).
2. **Permitted Use**: Source code and application are intended exclusively for educational, research, and demonstration purposes.
3. **Commercial Restrictions**: Commercial exploitation or sale of any platform component is prohibited without written permission from the project team.
4. **Attribution**: Redistribution or modification must acknowledge the DART Intelligence Project Team and EASTC.
5. **Third-Party Components**: Relies on third-party libraries (Streamlit, Pandas, Plotly, NumPy, Scikit-Learn, OpenPyXL, Joblib) which are subject to their own respective open-source licenses.
6. **No Warranty**: Provided "as is" without warranty of any kind.

---

# Copyright

Copyright © 2026 DART Intelligence Project Team.  
All Rights Reserved.

---

# Disclaimer

- **Academic Prototype**: DART Intelligence is an academic prototype developed for educational and research purposes.
- **DART Status**: It is not an official software product of Dar Rapid Transit (DART).
- **Academic Scope**: The project demonstrates the application of data analytics, machine learning, and decision support concepts in an academic environment.
