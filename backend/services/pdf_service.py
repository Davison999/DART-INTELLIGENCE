"""PDF Compilation Service for DART Intelligence reports."""

import datetime
from pathlib import Path

class PdfService:
    """Service to handle low-level PDF byte stream compilation."""

    @staticmethod
    def generate_pdf_bytes(
        report_type: str, 
        summary: dict, 
        recommendations: list, 
        start_date: str, 
        end_date: str,
        metadata: dict
    ) -> bytes:
        """
        Compiles custom PDF byte streams from raw report telemetry.
        """
        # Determine if DART logo file exists
        root_dir = Path(__file__).resolve().parent.parent.parent
        logo_path = root_dir / "frontend" / "assets" / "logos" / "dart_logo.svg"
        logo_exists = logo_path.exists()

        content_lines = [
            # Blue Header Bar
            "q",
            "0.07 0.12 0.20 rg",
            "30 760 535 45 re",
            "f",
            "Q",
        ]

        # Draw DART branding logo if available
        if logo_exists:
            content_lines.extend([
                # Draw two corporate overlapping loop boxes representing DART logo
                "q",
                "0.23 0.51 0.96 rg",  # Blue loop
                "45 778 14 12 re",
                "f",
                "0.06 0.73 0.51 rg",  # Green loop
                "52 772 14 12 re",
                "f",
                "Q",
                # Title Text shifted to make room for logo
                "BT",
                "/F2 14 Tf",
                "1 1 1 rg",
                "75 778 Td",
                f"({report_type.upper()} MANAGEMENT REPORT) Tj",
                "ET",
            ])
        else:
            content_lines.extend([
                # White Title Text in Header Bar
                "BT",
                "/F2 15 Tf",
                "1 1 1 rg",
                "45 778 Td",
                f"({report_type.upper()} MANAGEMENT REPORT) Tj",
                "ET",
            ])

        # Add remaining sections
        content_lines.extend([
            # Subtitle
            "BT",
            "/F1 9 Tf",
            "0.8 0.8 0.8 rg",
            "350 778 Td",
            f"(Period: {start_date} to {end_date}) Tj",
            "ET",
            
            # Section: Executive Summary
            "BT",
            "/F2 11 Tf",
            "0.07 0.12 0.20 rg",
            "30 725 Td",
            "(1. EXECUTIVE SUMMARY & KEY PERFORMANCE INDICATORS) Tj",
            "ET",
            
            "q",
            "0.85 0.85 0.85 RG",
            "1 w",
            # Draw 6 KPI boxes
            "30 645 165 60 re S",
            "30 570 165 60 re S",
            "215 645 165 60 re S",
            "215 570 165 60 re S",
            "400 645 165 60 re S",
            "400 570 165 60 re S",
            "Q",
        ])
        
        kpis = [
            ("TOTAL PASSENGERS", f"{summary['total_passengers']:,}", 30, 645),
            ("FARE REVENUE (TZS)", f"{int(summary['total_revenue']):,}", 215, 645),
            ("DAILY AVERAGE", f"{summary['avg_daily_passengers']:,}", 400, 645),
            ("SMART CARD SHARE", f"{summary['smart_card_share']}%", 30, 570),
            ("BUSIEST ROUTE", summary['busiest_route'], 215, 570),
            ("BUSIEST STATION", summary['busiest_station'], 400, 570),
        ]
        
        for title, val, bx, by in kpis:
            if len(val) > 28:
                val = val[:25] + "..."
            content_lines.extend([
                "BT",
                "/F2 7 Tf",
                "0.4 0.4 0.4 rg",
                f"{bx + 10} {by + 45} Td",
                f"({title}) Tj",
                "ET",
                "BT",
                "/F2 10 Tf",
                "0.07 0.12 0.20 rg",
                f"{bx + 10} {by + 20} Td",
                f"({val}) Tj",
                "ET"
            ])
            
        # Anomaly Detection Summary
        content_lines.extend([
            "BT",
            "/F2 11 Tf",
            "0.07 0.12 0.20 rg",
            "30 535 Td",
            "(2. OPERATIONAL RISK ASSESSMENT & ANOMALY DETECTION) Tj",
            "ET",
            
            "BT",
            "/F1 9 Tf",
            "0.2 0.2 0.2 rg",
            "40 515 Td",
            f"(Suspicious Smart Card Sharing Cases detected: {summary['suspicious_cases']}) Tj",
            "ET",
            
            "BT",
            "/F1 9 Tf",
            "40 495 Td",
            f"(High Risk Cases requiring immediate review: {summary['high_risk_cases']}) Tj",
            "ET",
            
            "BT",
            "/F1 9 Tf",
            "40 475 Td",
            f"(Most Affected Station Hubs: {summary['most_affected_stations']}) Tj",
            "ET",
            
            "BT",
            "/F1 9 Tf",
            "40 455 Td",
            f"(Most Affected Route Corridors: {summary['most_affected_routes']}) Tj",
            "ET",
        ])
        
        # Future Projections
        content_lines.extend([
            "BT",
            "/F2 11 Tf",
            "0.07 0.12 0.20 rg",
            "30 420 Td",
            "(3. SYSTEM CAPACITY & DEMAND FORECAST SUMMARY) Tj",
            "ET",
            
            "BT",
            "/F1 9 Tf",
            "0.2 0.2 0.2 rg",
            "40 400 Td",
            f"(Projected Future Passenger Demand Level: {summary['demand_level']}) Tj",
            "ET",
        ])
        
        # Recommendations
        content_lines.extend([
            "BT",
            "/F2 11 Tf",
            "0.07 0.12 0.20 rg",
            "30 340 Td",
            "(4. OPERATIONS MANAGEMENT RECOMMENDATIONS) Tj",
            "ET",
        ])
        
        y_rec = 315
        for rec in recommendations:
            lines = []
            words = rec.split(' ')
            curr_line = ""
            for word in words:
                if len(curr_line + " " + word) > 85:
                    lines.append(curr_line)
                    curr_line = word
                else:
                    curr_line = curr_line + " " + word if curr_line else word
            if curr_line:
                lines.append(curr_line)
                
            for i, line in enumerate(lines):
                prefix = "* " if i == 0 else "  "
                content_lines.extend([
                    "BT",
                    "/F1 8.5 Tf",
                    "0.1 0.1 0.1 rg",
                    f"45 {y_rec} Td",
                    f"({prefix}{line}) Tj",
                    "ET"
                ])
                y_rec -= 15
                
        # Footer with report metadata
        cur_time = metadata.get("generation_time") or datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        dataset_id = str(metadata.get("dataset_id") or "N/A").replace("(", "[").replace(")", "]")
        generated_by = str(metadata.get("generated_by") or "System Administrator").replace("(", "[").replace(")", "]")
        
        footer_text = f"DART Intelligence - Executive Decision Support Report | Generated: {cur_time} | Dataset: {dataset_id} | By: {generated_by}"
        content_lines.extend([
            "q",
            "0.8 0.8 0.8 RG",
            "30 55 535 1 re S",
            "Q",
            "BT",
            "/F1 7 Tf",
            "0.5 0.5 0.5 rg",
            f"30 40 Td",
            f"({footer_text}) Tj",
            "ET",
            "BT",
            "/F1 7.5 Tf",
            "500 40 Td",
            "(Page 1 of 1) Tj",
            "ET"
        ])
        
        stream_content = "\n".join(content_lines)
        
        catalog = "<< /Type /Catalog /Pages 2 0 R >>"
        pages = "<< /Type /Pages /Kids [ 3 0 R ] /Count 1 >>"
        page = "<< /Type /Page /Parent 2 0 R /MediaBox [ 0 0 595.28 841.89 ] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>"
        font1 = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
        font2 = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"
        
        stream_bytes = stream_content.encode("utf-8")
        contents = f"<< /Length {len(stream_bytes)} >>\nstream\n"
        contents_end = "\nstreamend" if "streamend" in stream_content else "\nendstream"
        
        pdf_parts = [
            b"%PDF-1.4\n",
        ]
        
        offsets = {}
        
        def append_obj(idx, content_header, content_body, content_footer=b""):
            offsets[idx] = sum(len(p) for p in pdf_parts)
            pdf_parts.append(f"{idx} 0 obj\n".encode("ascii"))
            pdf_parts.append(content_header)
            pdf_parts.append(content_body)
            pdf_parts.append(content_footer)
            pdf_parts.append(b"\nendobj\n")
            
        append_obj(1, catalog.encode("utf-8"), b"")
        append_obj(2, pages.encode("utf-8"), b"")
        append_obj(3, page.encode("utf-8"), b"")
        append_obj(4, font1.encode("utf-8"), b"")
        append_obj(5, font2.encode("utf-8"), b"")
        append_obj(6, contents.encode("utf-8"), stream_bytes, contents_end.encode("utf-8"))
        
        xref_offset = sum(len(p) for p in pdf_parts)
        
        xref_lines = [
            "xref",
            f"0 {len(offsets) + 1}",
            "0000000000 65535 f "
        ]
        for idx in range(1, len(offsets) + 1):
            off = offsets[idx]
            xref_lines.append(f"{off:010d} 00000 n ")
            
        pdf_parts.append(("\n".join(xref_lines) + "\n").encode("ascii"))
        
        trailer = [
            "trailer",
            f"<< /Size {len(offsets) + 1} /Root 1 0 R >>",
            "startxref",
            f"{xref_offset}",
            "%%EOF"
        ]
        pdf_parts.append(("\n".join(trailer) + "\n").encode("ascii"))
        
        return b"".join(pdf_parts)
