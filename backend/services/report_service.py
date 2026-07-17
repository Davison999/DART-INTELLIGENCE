"""Management Reports and Export Service."""

import base64
from datetime import datetime
from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import pandas as pd

from backend.services.forecast_service import ForecastService
from backend.services.passenger_service import PassengerService
from backend.services.revenue_service import RevenueService
from backend.services.station_service import StationService
from backend.services.pdf_service import PdfService

class ReportService:
    """Service to orchestrate management reports and exports."""

    @staticmethod
    def get_report_metadata() -> dict:
        """
        Gathers report metadata safely, avoiding session_state dependencies where possible.
        """
        generation_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        from backend.services.dataset_service import DatasetService
        active_meta = DatasetService.get_active_dataset_metadata()
        dataset_id = active_meta["id"] if active_meta else "N/A"

        try:
            import streamlit as st
            from config.constants import SESSION_USER_KEY
            user_obj = st.session_state.get(SESSION_USER_KEY)
            current_user = user_obj.get("name", "System Administrator") if user_obj else "System Administrator"
        except Exception:
            current_user = "System Administrator"

        return {
            "generation_time": generation_time,
            "dataset_id": dataset_id,
            "generated_by": current_user
        }

    @staticmethod
    def calculate_passenger_metrics(filtered: pd.DataFrame) -> tuple[int, int]:
        """Calculates total and daily average passenger numbers."""
        if not filtered.empty:
            if "transaction_id" in filtered.columns:
                total_passengers = int(filtered["transaction_id"].count())
                daily_totals = filtered.groupby("date_only")["transaction_id"].count()
                avg_daily = int(daily_totals.mean())
            else:
                total_passengers = int(filtered["passenger_count"].sum())
                daily_totals = filtered.groupby("date_only")["passenger_count"].sum()
                avg_daily = int(daily_totals.mean())
        else:
            total_passengers = 0
            avg_daily = 0
        return total_passengers, avg_daily

    @staticmethod
    def calculate_revenue_metrics(revenue_df: pd.DataFrame) -> float:
        """Calculates total fare revenue."""
        return float(revenue_df["fare_revenue"].sum()) if not revenue_df.empty else 0.0

    @staticmethod
    def calculate_detection_metrics(start_date, end_date, station: str, route: str, filtered: pd.DataFrame) -> dict:
        """Computes risk cases and anomaly metrics using stored dataset prediction results."""
        from backend.services.dataset_service import DatasetService, DATASETS_DIR
        active_meta = DatasetService.get_active_dataset_metadata()
        
        alerts_df = pd.DataFrame()
        if active_meta:
            dataset_id = active_meta["id"]
            alerts_path = DATASETS_DIR / f"{dataset_id}_alerts.csv"
            if alerts_path.exists():
                try:
                    alerts_df = pd.read_csv(alerts_path)
                except Exception:
                    pass

        if not alerts_df.empty:
            alerts_df = alerts_df.copy()
            alerts_df["date_only"] = pd.to_datetime(alerts_df["first_seen"]).dt.date
            mask = (alerts_df["date_only"] >= start_date) & (alerts_df["date_only"] <= end_date)
            if station != "All Stations":
                mask &= (alerts_df["station"] == station)
            if route != "All Routes":
                mask &= (alerts_df["route"] == route)
            filtered_alerts = alerts_df[mask].copy()
        else:
            filtered_alerts = pd.DataFrame()
            
        suspicious_cases = len(filtered_alerts)
        high_risk_cases = len(filtered_alerts[filtered_alerts["prediction"] == "High Risk"]) if not filtered_alerts.empty else 0
        most_affected_stations = ", ".join(filtered_alerts["station"].value_counts().index.tolist()[:2]) if not filtered_alerts.empty else "None"
        most_affected_routes = ", ".join(filtered_alerts["route"].value_counts().index.tolist()[:2]) if not filtered_alerts.empty else "None"
        
        # Calculate normal transactions
        flagged_txn_ids = set()
        for _, alert in filtered_alerts.iterrows():
            if "transaction_id" in alert and alert["transaction_id"]:
                flagged_txn_ids.add(alert["transaction_id"])
                
        total_passengers, _ = ReportService.calculate_passenger_metrics(filtered)
        if not filtered.empty and "transaction_id" in filtered.columns:
            normal_transactions = int((~filtered["transaction_id"].isin(flagged_txn_ids)).sum())
        else:
            normal_transactions = max(0, total_passengers - suspicious_cases)

        return {
            "suspicious_cases": suspicious_cases,
            "normal_transactions": normal_transactions,
            "high_risk_cases": high_risk_cases,
            "most_affected_stations": most_affected_stations,
            "most_affected_routes": most_affected_routes,
        }

    @staticmethod
    def calculate_forecast_metrics(station: str, route: str, start_date=None, end_date=None) -> dict:
        """Retrieves demand forecasting levels."""
        forecast = ForecastService.evaluate_future_demand(station, route, start_date, end_date)
        return {
            "demand_level": forecast["demand_level"],
            "recommendation": forecast["recommendation"],
        }

    @staticmethod
    def get_report_summary(
        start_date, 
        end_date, 
        station: str = "All Stations", 
        route: str = "All Routes", 
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> dict:
        """Compiles passenger, revenue, detection, and forecasting analytics into a unified summary."""
        filtered = PassengerService._filter_active_dataset(
            start_date=start_date,
            end_date=end_date,
            station=station,
            route=route,
            card_type=card_type,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        revenue_df = RevenueService.get_revenue_summary(start_date, end_date, station, route, card_type, passenger_category, travel_period)
        route_df = PassengerService.get_route_utilization(
            station=station,
            route=route,
            passenger_category=passenger_category,
            travel_period=travel_period
        )
        station_df = StationService.get_busy_stations(5, start_date, end_date, station, route, card_type, passenger_category, travel_period)
        
        # Helper calculations
        total_passengers, avg_daily = ReportService.calculate_passenger_metrics(filtered)
        total_revenue = ReportService.calculate_revenue_metrics(revenue_df)
        detection = ReportService.calculate_detection_metrics(start_date, end_date, station, route, filtered)
        forecast = ReportService.calculate_forecast_metrics(station, route, start_date, end_date)

        # Smart card share (returns 0 instead of 100 when empty)
        if not filtered.empty and "card_share" in filtered.columns:
            card_share = int(filtered["card_share"].mean() * 100)
        else:
            card_share = 0

        busiest_station = station if station != "All Stations" else (station_df.iloc[0]["station"] if not station_df.empty else "Not Available")
        busiest_route = route if route != "All Routes" else (route_df.iloc[0]["route"] if not route_df.empty else "Not Available")

        return {
            "total_passengers": total_passengers,
            "total_revenue": total_revenue,
            "avg_daily_passengers": avg_daily,
            "smart_card_share": card_share,
            "busiest_station": busiest_station,
            "busiest_route": busiest_route,
            "demand_level": forecast["demand_level"],
            "recommendation": forecast["recommendation"],
            "suspicious_cases": detection["suspicious_cases"],
            "normal_transactions": detection["normal_transactions"],
            "high_risk_cases": detection["high_risk_cases"],
            "most_affected_stations": detection["most_affected_stations"],
            "most_affected_routes": detection["most_affected_routes"],
        }

    @staticmethod
    def build_report_tables(
        start_date, 
        end_date, 
        station: str = "All Stations", 
        route: str = "All Routes", 
        card_type: str = "All Card Types",
        passenger_category: str = "All Categories",
        travel_period: str = "All Periods"
    ) -> dict:
        """Gathers sub-tables for the report."""
        return {
            "passenger_trend": PassengerService.get_passenger_flow(
                start_date=start_date,
                end_date=end_date,
                station=station,
                route=route,
                card_type=card_type,
                passenger_category=passenger_category,
                travel_period=travel_period
            ),
            "revenue_trend": RevenueService.get_revenue_summary(start_date, end_date, station, route, card_type, passenger_category, travel_period),
            "route_utilization": PassengerService.get_route_utilization(
                station=station,
                route=route,
                passenger_category=passenger_category,
                travel_period=travel_period
            ),
            "station_rankings": StationService.get_busy_stations(5, start_date, end_date, station, route, card_type, passenger_category, travel_period),
        }

    @staticmethod
    def build_recommendations(summary: dict) -> list:
        """Data-driven operational and security recommendations engine."""
        recs = []
        
        demand = summary.get("demand_level", "LOW")
        avg_daily = summary.get("avg_daily_passengers", 0)
        
        # 1. Capacity / Fleet optimization recommendation
        if demand == "HIGH" or avg_daily > 10000:
            recs.append(f"High Capacity Recommendation: Active demand is categorized as {demand} with {avg_daily:,} average daily passengers. We recommend deploying high-capacity articulated buses to prevent station congestion.")
        elif demand == "MEDIUM" or avg_daily > 5000:
            recs.append(f"Standard Schedule Recommendation: Current average demand ({avg_daily:,} passengers/day) is stable. Maintain regular 8-minute headway frequency and optimize peak schedules.")
        else:
            recs.append(f"Low Demand Optimization: Fleet utilization is low ({avg_daily:,} daily average). Consolidate off-peak runs and schedule fleet servicing cycles.")
            
        # 2. Revenue Collection and Card Share recommendation
        card_share = summary.get("smart_card_share", 0)
        if card_share < 85:
            recs.append(f"Revenue Collection Action: Contactless Smart Card share is currently at {card_share}%. Accelerate promotion of smart cards at fare gates to reduce cash queue bottleneck times and improve electronic revenue security.")
        else:
            recs.append(f"Revenue Security Recommendation: High smart card adoption ({card_share}%). Conduct regular validator hardware checks to avoid connection drops.")
            
        # 3. Security alert and anomaly recommendations
        sc_count = summary.get("suspicious_cases", 0)
        high_risk = summary.get("high_risk_cases", 0)
        most_affected_stations = summary.get("most_affected_stations", "None")
        
        if sc_count > 0:
            recs.append(f"Fraud Prevention Action: Detected {sc_count} card reuse instances ({high_risk} flagged as High Risk) primarily concentrated at {most_affected_stations}. Dispatch ticket inspectors to verify cardholder identification at validator barriers.")
        else:
            recs.append("Operational Security: Anomaly detection scans report zero card reuse violations. Continue regular validation audits.")
            
        # 4. Terminal & Corridor scheduling
        b_station = summary.get("busiest_station", "Not Available")
        b_route = summary.get("busiest_route", "Not Available")
        
        if b_station != "Not Available":
            recs.append(f"Terminal Crowd Management: Busiest station identified as {b_station}. Recommend introducing crowd-control barriers during Morning and Evening peak travel times.")
        if b_route != "Not Available":
            recs.append(f"Corridor Fleet Scheduling: Busiest corridor identified as {b_route}. Increase bus dispatch frequency on this route to maintain passenger comfort.")
            
        return recs

    @staticmethod
    def _target_path(folder: str, report_type: str, suffix: str) -> Path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_type = report_type.lower().replace(" ", "_")
        target_dir = Path(__file__).resolve().parent.parent.parent / "reports" / folder
        target_dir.mkdir(parents=True, exist_ok=True)
        return target_dir / f"DART_{safe_type}_{timestamp}.{suffix}"

    @staticmethod
    def _column_name(index: int) -> str:
        name = ""
        while index:
            index, remainder = divmod(index - 1, 26)
            name = chr(65 + remainder) + name
        return name

    @staticmethod
    def _sheet_xml(rows: list) -> str:
        row_xml = []
        for row_idx, row in enumerate(rows, start=1):
            cells = []
            for col_idx, value in enumerate(row, start=1):
                ref = f"{ReportService._column_name(col_idx)}{row_idx}"
                value_text = escape("" if value is None else str(value))
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{value_text}</t></is></c>')
            row_xml.append(f'<row r="{row_idx}">{"".join(cells)}</row>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(row_xml)}</sheetData>'
            '</worksheet>'
        )

    @staticmethod
    def _write_minimal_xlsx(filepath: Path, sheets: list):
        sheet_overrides = "".join(
            f'<Override PartName="/xl/worksheets/sheet{idx}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            for idx, _ in enumerate(sheets, start=1)
        )
        sheet_nodes = "".join(
            f'<sheet name="{escape(name[:31])}" sheetId="{idx}" r:id="rId{idx}"/>'
            for idx, (name, _) in enumerate(sheets, start=1)
        )
        sheet_rels = "".join(
            f'<Relationship Id="rId{idx}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{idx}.xml"/>'
            for idx, _ in enumerate(sheets, start=1)
        )

        with ZipFile(filepath, "w", ZIP_DEFLATED) as workbook:
            workbook.writestr(
                "[Content_Types].xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                '<Default Extension="xml" ContentType="application/xml"/>'
                '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                f"{sheet_overrides}</Types>",
            )
            workbook.writestr(
                "_rels/.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                '</Relationships>',
            )
            workbook.writestr(
                "xl/workbook.xml",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
                f"<sheets>{sheet_nodes}</sheets></workbook>",
            )
            workbook.writestr(
                "xl/_rels/workbook.xml.rels",
                '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                f"{sheet_rels}</Relationships>",
            )
            for idx, (_, rows) in enumerate(sheets, start=1):
                workbook.writestr(f"xl/worksheets/sheet{idx}.xml", ReportService._sheet_xml(rows))

    @staticmethod
    def export_csv_report(report_type: str, start_date, end_date, filters: dict) -> str:
        """Exports report summary to a CSV file."""
        filepath = ReportService._target_path("csv", report_type, "csv")
        summary = ReportService.get_report_summary(start_date, end_date, **filters)
        rows = [{"Metric": key.replace("_", " ").title(), "Value": value} for key, value in summary.items()]
        pd.DataFrame(rows).to_csv(filepath, index=False)
        return str(filepath)

    @staticmethod
    def export_excel_report(report_type: str, start_date, end_date, filters: dict) -> str:
        """Exports summary and rankings sub-tables to an Excel spreadsheet."""
        filepath = ReportService._target_path("excel", report_type, "xlsx")
        summary = ReportService.get_report_summary(start_date, end_date, **filters)
        tables = ReportService.build_report_tables(start_date, end_date, **filters)

        try:
            with pd.ExcelWriter(filepath, engine="openpyxl") as writer:
                pd.DataFrame([summary]).to_excel(writer, sheet_name="Executive Summary", index=False)
                for sheet_name, df in tables.items():
                    df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
        except ModuleNotFoundError:
            sheets = [
                ("Executive Summary", [list(summary.keys()), list(summary.values())]),
            ]
            for sheet_name, df in tables.items():
                sheets.append((sheet_name[:31], [df.columns.tolist()] + df.astype(str).values.tolist()))
            ReportService._write_minimal_xlsx(filepath, sheets)
        return str(filepath)

    @staticmethod
    def export_html_report(report_type: str, start_date, end_date, filters: dict) -> str:
        """Exports report details as an HTML page, embedding logo if available."""
        filepath = ReportService._target_path("html", report_type, "html")
        summary = ReportService.get_report_summary(start_date, end_date, **filters)
        recommendations = ReportService.build_recommendations(summary)
        tables = ReportService.build_report_tables(start_date, end_date, **filters)
        metadata = ReportService.get_report_metadata()

        # Optional DART Logo HTML Embedding
        logo_path = Path(__file__).resolve().parent.parent.parent / "frontend" / "assets" / "logos" / "dart_logo.svg"
        logo_html = ""
        if logo_path.exists():
            try:
                with open(logo_path, "rb") as f:
                    logo_b64 = base64.b64encode(f.read()).decode("utf-8")
                    logo_html = f'<img src="data:image/svg+xml;base64,{logo_b64}" width="80" height="80" style="display: block; margin-bottom: 12px;" />'
            except Exception:
                pass

        # Route Utilization Table HTML
        ru_df = tables["route_utilization"]
        ru_rows = ""
        if not ru_df.empty:
            for _, row in ru_df.iterrows():
                ru_rows += f"<tr><td>{escape(str(row.get('route')))}</td><td>{int(row.get('passenger_count', 0)):,}</td></tr>"
        else:
            ru_rows = "<tr><td colspan='2'>No route data available</td></tr>"

        # Station Rankings Table HTML
        sr_df = tables["station_rankings"]
        sr_rows = ""
        if not sr_df.empty:
            for _, row in sr_df.iterrows():
                status = row.get("status", "Low")
                if status == "Critical":
                    status_color = "color: #EF4444;"
                elif status == "High":
                    status_color = "color: #F97316;"
                elif status == "Moderate":
                    status_color = "color: #F59E0B;"
                else:
                    status_color = "color: #10B981;"
                sr_rows += f"<tr><td>{escape(str(row.get('station')))}</td><td>{int(row.get('total_boardings', 0)):,}</td><td style='{status_color} font-weight: bold;'>{escape(str(status))}</td></tr>"
        else:
            sr_rows = "<tr><td colspan='3'>No station data available</td></tr>"

        cards = "\n".join(
            f"<div class='card'><span>{key.replace('_', ' ').title()}</span><strong>{value}</strong></div>"
            for key, value in summary.items()
            if key != "recommendation"
        )
        rec_items = "\n".join(f"<li>{item}</li>" for item in recommendations)
        html = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>DART {report_type} Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #132033; }}
    .header-bar {{ border-bottom: 2px solid #132033; padding-bottom: 16px; margin-bottom: 20px; }}
    h1 {{ margin: 0; color: #132033; }}
    .metadata-row {{ display: flex; justify-content: space-between; margin-top: 8px; font-size: 13px; color: #667085; }}
    .grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 24px 0; }}
    .card {{ border: 1px solid #d8dee9; border-radius: 8px; padding: 14px; }}
    .card span {{ display: block; color: #667085; font-size: 12px; text-transform: uppercase; margin-bottom: 8px; }}
    .card strong {{ font-size: 18px; }}
    .report-table {{ width: 100%; border-collapse: collapse; margin: 16px 0; font-size: 14px; }}
    .report-table th, .report-table td {{ border: 1px solid #d8dee9; padding: 10px 12px; text-align: left; }}
    .report-table th {{ background-color: #f8f9fa; color: #132033; font-weight: bold; }}
    .report-table tr:nth-child(even) {{ background-color: #fafbfd; }}
    li {{ margin-bottom: 8px; }}
    .footer {{ border-top: 1px solid #d8dee9; margin-top: 40px; padding-top: 12px; font-size: 11px; color: #888; display: flex; justify-content: space-between; }}
  </style>
</head>
<body>
  <div class="header-bar">
    {logo_html}
    <h1>DART {report_type} Report</h1>
    <div class="metadata-row">
      <div><strong>Period:</strong> {start_date} to {end_date}</div>
      <div><strong>Active Dataset ID:</strong> {metadata['dataset_id']}</div>
      <div><strong>Generated By:</strong> {metadata['generated_by']}</div>
      <div><strong>Generated At:</strong> {metadata['generation_time']}</div>
    </div>
  </div>
  <div class="grid">{cards}</div>
  
  <h2>Operational Metrics Summary</h2>
  <div style="display: flex; gap: 20px;">
    <div style="flex: 1;">
      <h3>Station Hub Rankings</h3>
      <table class="report-table">
        <thead>
          <tr><th>Station Hub</th><th>Daily Boardings</th><th>Operational Status</th></tr>
        </thead>
        <tbody>
          {sr_rows}
        </tbody>
      </table>
    </div>
    <div style="flex: 1;">
      <h3>Route Utilization</h3>
      <table class="report-table">
        <thead>
          <tr><th>Route Corridor</th><th>Passenger Volume (Taps)</th></tr>
        </thead>
        <tbody>
          {ru_rows}
        </tbody>
      </table>
    </div>
  </div>
  
  <h2>Management Recommendation</h2>
  <p>{summary['recommendation']}</p>
  <h2>Operational Actions</h2>
  <ul>{rec_items}</ul>

  <div class="footer">
    <span>DART Intelligence – Executive Decision Support Report</span>
    <span>Page 1 of 1</span>
  </div>
</body>
</html>"""
        filepath.write_text(html, encoding="utf-8")
        return str(filepath)

    @staticmethod
    def generate_pdf_report(report_type: str, filters: dict) -> str:
        """Orchestrates summary compilation and calls PdfService to write the PDF file."""
        filepath = ReportService._target_path("pdf", f"{report_type}_report", "pdf")
        
        filters_copy = filters.copy()
        today = datetime.now().date()
        start_date = filters_copy.pop("start_date", today)
        end_date = filters_copy.pop("end_date", today)
        
        summary = ReportService.get_report_summary(start_date, end_date, **filters_copy)
        recommendations = ReportService.build_recommendations(summary)
        metadata = ReportService.get_report_metadata()
        
        # Offload raw PDF syntax creation to PdfService
        pdf_bytes = PdfService.generate_pdf_bytes(
            report_type, 
            summary, 
            recommendations, 
            str(start_date), 
            str(end_date),
            metadata
        )
        
        with open(filepath, "wb") as f:
            f.write(pdf_bytes)
            
        return str(filepath)

    @staticmethod
    def generate_excel_report(report_type: str, filters: dict) -> str:
        """Utility wrapper for exporting Excel summaries."""
        today = datetime.now().date()
        start_date = filters.pop("start_date", today)
        end_date = filters.pop("end_date", today)
        return ReportService.export_excel_report(report_type, start_date, end_date, filters)
