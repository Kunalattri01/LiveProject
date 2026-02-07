from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from io import BytesIO

def Generated_Excel(data, headers, sheet_name="Report", file_path=None):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet_name

    # Styling
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill("solid", fgColor="4F81BD")
    center_alignment = Alignment(horizontal="center", vertical="center")
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )
    
    # Special styling for the last row or total rows
    total_row_fill = PatternFill("solid", fgColor="D9E1F2")  # Light grey fill for total rows
    total_font = Font(bold=True, color="000000")  # Black bold font for total rows

    # Add headers
    ws.append(headers)
    for cell in ws[1]:
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = center_alignment
        cell.border = thin_border

    # Add data with special styling
    for idx, row in enumerate(data, start=2):  # Start from row 2 because headers are row 1
        ws.append(row)
        for cell in ws[idx]:
            cell.alignment = center_alignment
            cell.border = thin_border
            
            # Apply special styling for total row or last row
            if idx == len(data) + 1:  # Last row (after all data is added)
                cell.fill = total_row_fill
                cell.font = total_font
            elif "Total" in str(row):  # Check if 'Total' appears in any cell of the row
                cell.fill = total_row_fill
                cell.font = total_font

    # Adjust column widths
    for col in ws.columns:
        max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
        ws.column_dimensions[col[0].column_letter].width = max_length + 2

    # Save to file or BytesIO
    if file_path:
        if hasattr(file_path, "write"):  # If it's a BytesIO object
            wb.save(file_path)
        else:  # Save to actual file path
            import os
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            wb.save(file_path)
    return wb
