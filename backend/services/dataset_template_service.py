"""Official DART Intelligence dataset template utilities."""

from io import BytesIO
from difflib import get_close_matches

import pandas as pd


REQUIRED_TEMPLATE_COLUMNS = [
    "travel_date",
    "travel_time",
    "card_id",
    "passenger_id",
    "station",
    "route",
    "passenger_count",
    "card_type",
    "fare_amount",
]

OPTIONAL_TEMPLATE_COLUMNS = [
    "transaction_id",
    "passenger_category",
    "bus_id",
    "trip_id",
    "direction",
]

OFFICIAL_TEMPLATE_COLUMNS = [
    "transaction_id",
    "travel_date",
    "travel_time",
    "card_id",
    "passenger_id",
    "station",
    "route",
    "passenger_count",
    "card_type",
    "fare_amount",
    "passenger_category",
    "bus_id",
    "trip_id",
    "direction",
]

COLUMN_ALIASES = {
    "date": "travel_date",
    "datetime": "travel_date",
    "journey_date": "travel_date",
    "boarding_date": "travel_date",
    "time": "travel_time",
    "boarding_time": "travel_time",
    "journey_time": "travel_time",
    "smart_card_id": "card_id",
    "smart_card": "card_id",
    "card": "card_id",
    "card_number": "card_id",
    "card_no": "card_id",
    "passenger": "passenger_id",
    "passenger_no": "passenger_id",
    "passenger_number": "passenger_id",
    "passenger_code": "passenger_id",
    "user_id": "passenger_id",
    "txn_id": "transaction_id",
    "boarding_id": "transaction_id",
    "tap_id": "transaction_id",
    "station_name": "station",
    "brt_station": "station",
    "route_name": "route",
    "line": "route",
    "passengers": "passenger_count",
    "boarding_count": "passenger_count",
    "ticket_count": "passenger_count",
    "ticket_type": "card_type",
    "fare_type": "card_type",
    "payment_method": "card_type",
    "payment_type": "card_type",
    "fare": "fare_amount",
    "amount": "fare_amount",
    "revenue": "fare_amount",
    "category": "passenger_category",
    "vehicle_id": "bus_id",
    "vehicle": "bus_id",
    "trip": "trip_id",
    "route_direction": "direction",
}



def normalize_column_name(name: str) -> str:
    normalized = str(name).strip()
    normalized = normalized.replace(" ", "_")
    normalized = normalized.replace("-", "_")
    normalized = normalized.replace("/", "_")
    normalized = normalized.lower()
    normalized = "".join(
        "_" + c.lower() if c.isupper() and i > 0 and str(name)[i - 1].islower() else c.lower()
        for i, c in enumerate(normalized)
    )
    while "__" in normalized:
        normalized = normalized.replace("__", "_")
    return normalized.strip("_")


def create_template_dataframe() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "transaction_id": "TXN00000001",
                "travel_date": "2026-06-01",
                "travel_time": "07:30",
                "card_id": "SC100245",
                "passenger_id": "P000001",
                "station": "Kimara",
                "route": "Route 1 (Kimara - Kivukoni)",
                "passenger_count": 1,
                "card_type": "Smart Card",
                "fare_amount": 1000,
                "passenger_category": "Ordinary",
                "bus_id": "DART-104",
                "trip_id": "TRIP-20260601-001",
                "direction": "Inbound",
            },
            {
                "transaction_id": "TXN00000002",
                "travel_date": "2026-06-01",
                "travel_time": "08:15",
                "card_id": "SC100246",
                "passenger_id": "P000002",
                "station": "Ubungo",
                "route": "Route 2 (Kimara - Gerezani)",
                "passenger_count": 1,
                "card_type": "Single-Ride QR",
                "fare_amount": 1000,
                "passenger_category": "Student",
                "bus_id": "DART-118",
                "trip_id": "TRIP-20260601-002",
                "direction": "Outbound",
            },
            {
                "transaction_id": "TXN00000003",
                "travel_date": "2026-06-02",
                "travel_time": "17:45",
                "card_id": "SC100245",
                "passenger_id": "P000001",
                "station": "Kivukoni",
                "route": "Route 3 (Morocco - Kivukoni)",
                "passenger_count": 1,
                "card_type": "Smart Card",
                "fare_amount": 1000,
                "passenger_category": "Ordinary",
                "bus_id": "DART-121",
                "trip_id": "TRIP-20260602-003",
                "direction": "Inbound",
            },
        ],
        columns=OFFICIAL_TEMPLATE_COLUMNS,
    )


def build_dataset_template_xlsx() -> bytes:
    output = BytesIO()
    template_df = create_template_dataframe()
    column_notes = pd.DataFrame(
        [
            {"column": col, "required": "Yes", "description": _column_description(col)}
            for col in REQUIRED_TEMPLATE_COLUMNS
        ]
        + [
            {"column": col, "required": "No", "description": _column_description(col)}
            for col in OPTIONAL_TEMPLATE_COLUMNS
        ]
    )

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        template_df.to_excel(writer, sheet_name="DART Dataset Template", index=False)
        column_notes.to_excel(writer, sheet_name="Column Guide", index=False)

        workbook = writer.book
        for sheet in workbook.worksheets:
            sheet.freeze_panes = "A2"
            for column_cells in sheet.columns:
                header = column_cells[0].value
                width = max(14, min(34, len(str(header)) + 4))
                sheet.column_dimensions[column_cells[0].column_letter].width = width

    return output.getvalue()


def compare_dataset_columns(detected_columns) -> dict:
    normalized_detected = {
        normalize_column_name(col): str(col)
        for col in detected_columns
    }
    mapped_detected = {
        COLUMN_ALIASES.get(normalized, normalized): original
        for normalized, original in normalized_detected.items()
    }

    rows = []
    missing_required = []
    for expected in OFFICIAL_TEMPLATE_COLUMNS:
        detected = mapped_detected.get(expected, "")
        if detected:
            suggestion = f"Use as {expected}" if normalize_column_name(detected) != expected else "Exact match"
        else:
            close = _closest_detected_column(expected, normalized_detected)
            suggestion = f"Rename {close} to {expected}" if close else f"Add column {expected}"
            if expected in REQUIRED_TEMPLATE_COLUMNS:
                missing_required.append(expected)
        rows.append(
            {
                "Expected Column": expected,
                "Detected Column": detected if detected else "Not detected",
                "Suggested Mapping": suggestion,
            }
        )

    return {
        "compatible": len(missing_required) == 0,
        "missing_required": missing_required,
        "comparison_rows": rows,
        "mapped_columns": mapped_detected,
    }


def rename_to_official_columns(df: pd.DataFrame) -> pd.DataFrame:
    rename_map = {}
    for col in df.columns:
        normalized = normalize_column_name(col)
        official = COLUMN_ALIASES.get(normalized, normalized)
        rename_map[col] = official
    return df.rename(columns=rename_map)


def _closest_detected_column(expected: str, normalized_detected: dict) -> str:
    possible = list(normalized_detected.keys())
    matches = get_close_matches(expected, possible, n=1, cutoff=0.58)
    return normalized_detected[matches[0]] if matches else ""


def _column_description(column: str) -> str:
    descriptions = {
        "transaction_id": "Unique transaction identifier for each boarding event.",
        "travel_date": "Date of travel in YYYY-MM-DD format.",
        "travel_time": "Boarding or trip time in HH:MM format.",
        "card_id": "Unique Smart Card identifier.",
        "passenger_id": "Unique passenger identifier.",
        "station": "DART station name, for example Kimara or Ubungo.",
        "route": "DART route or corridor name.",
        "passenger_count": "Number of passengers recorded for the row.",
        "card_type": "Ticketing method, for example Smart Card or Single-Ride QR.",
        "fare_amount": "Fare amount per passenger or transaction value in TZS.",
        "passenger_category": "Optional passenger group, for example Ordinary or Student.",
        "bus_id": "Optional vehicle or bus identifier.",
        "trip_id": "Optional trip identifier.",
        "direction": "Optional trip direction, for example Inbound or Outbound.",
    }
    return descriptions[column]
