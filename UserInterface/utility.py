from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from datetime import date
from io import BytesIO


def Get_Excel(grouped_data, filename="Special.xlsx"):
    """Generate Excel report with all records in the first sheet and grouped sheets afterward."""
    
    current_date = date.today().strftime("%d-%b-%Y")
    excel_buffer = BytesIO()

    # === Styling Helpers ===
    def style_cell(cell, bold=False, italic=False, font_size=11, wrap=True):
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=wrap)
        cell.border = Border(
            left=Side(style='thin'), right=Side(style='thin'),
            top=Side(style='thin'), bottom=Side(style='thin')
        )
        cell.font = Font(bold=bold, italic=italic, size=font_size)

    def merge_and_style(ws, range_str, value, bold=True, italic=False, font_size=11):
        ws.merge_cells(range_str)
        cell = ws[range_str.split(":")[0]]
        cell.value = value
        style_cell(cell, bold=bold, italic=italic, font_size=font_size)

    # === Create Workbook ===
    wb = Workbook()
    ws_all = wb.active
    ws_all.title = "ALL"

    # Header for the "ALL" sheet
    merge_and_style(ws_all, "B1:S1", f"ALL FABRIC RECORDS (REPORT DATE - {current_date})", bold=True, italic=True, font_size=16)
    
    headers = [
        "STYLE NO", "ORDER NO", "PROD START", "X FACTORY", "FABRIC", "COLOR", "NO OF PCS", "QTY MTR",
        "GREIGE START", "GREIGE END", "FOB REC", "PROCESS START", "PROCESS END",
        "RCV QTY", "BAL QTY", "PROD ISSUE QTY", "REMARKS", "PO NO", "FABRIC TYPE", "BUYER", "MERCHANT"
    ]

    for col_idx, title in enumerate(headers, start=2):
        cell = ws_all.cell(row=3, column=col_idx, value=title)
        style_cell(cell, bold=True)

    row_counter = 4  # Start writing data below header

    # === Combine all records across groups ===
    for fab_group, rows in grouped_data.items():
        for row in rows:
            row_data = [
                row['STYLE_NO'],
                row['ORDER_NO'],
                row.get('Prod_Start_Date').strftime("%d-%b-%Y") if row.get('Prod_Start_Date') else '',
                row.get('Ex_Factory_Date').strftime("%d-%b-%Y") if row.get('Ex_Factory_Date') else row['DELIVERY_DATE'].strftime("%d-%b-%Y"),
                row['ITEM_CODE'],
                row['ORDER_COLOR'],
                row['NO_OF_PCS'],
                row['REQ_QTY'],
                row.get('Greige_Start_Date').strftime("%d-%b-%Y") if row.get('Greige_Start_Date') else '',
                row.get('Greige_End_Date').strftime("%d-%b-%Y") if row.get('Greige_End_Date') else '',
                row.get('FOB_Rcv_Date').strftime("%d-%b-%Y") if row.get('FOB_Rcv_Date') else '',
                row.get('Process_Start_Date').strftime("%d-%b-%Y") if row.get('Process_Start_Date') else '',
                row.get('Process_End_Date').strftime("%d-%b-%Y") if row.get('Process_End_Date') else '',
                row['RECEIVE_QTY'],
                row['Balance_Qty'],
                row['PROD_ISSUE_QTY'],
                row.get('Saved_Remarks', ''),
                row['PO_NO'],
                fab_group,
                row.get('BUYER_NAME', ''),
                row.get('MERCHANT', '')
            ]
            for c_idx, val in enumerate(row_data, start=2):
                cell = ws_all.cell(row=row_counter, column=c_idx, value=val)
                style_cell(cell)
            row_counter += 1

    # Adjust column widths in ALL sheet
    widths = [11, 11, 10, 10, 20, 15, 8, 10, 10, 10, 10, 10, 10, 10, 10, 15, 15, 12, 12, 15, 12]
    for i, width in enumerate(widths, start=2):
        ws_all.column_dimensions[get_column_letter(i)].width = width

    ws_all.row_dimensions[1].height = 25
    ws_all.row_dimensions[3].height = 25

    # === Create Grouped Sheets (as before) ===
    for fab_group, rows in grouped_data.items():
        safe_name = fab_group.replace("/", ".")[:31]
        ws = wb.create_sheet(title=safe_name)

        # Row 1
        merge_and_style(ws, "B1:N1", "STYLE FABRIC STATUS", bold=True, italic=True, font_size=18)
        merge_and_style(ws, "O1:S1", f"REPORT DATE - {current_date}", bold=True, italic=True, font_size=11)

        # Row 2
        merge_and_style(ws, "C2:I2", f"FABRIC TYPE - {fab_group}")
        merge_and_style(ws, "J2:N2", f"{rows[0]['BUYER_NAME']}")
        merge_and_style(ws, "O2:S2", f"MERCHANT - {rows[0]['MERCHANT']}")

        # Row 3 & 4 Headers
        fixed_cols = {
            "B3:B4": "STYLE NO",
            "C3:C4": "ORDER NO",
            "D3:D4": "PROD START",
            "E3:E4": "X FACTORY",
            "F3:F4": "FABRIC",
            "G3:G4": "COLOR",
            "H3:H4": "NO OF PCS",
            "I3:I4": "QTY MTR"
        }
        for rng, val in fixed_cols.items():
            merge_and_style(ws, rng, val)

        # GREIGE
        merge_and_style(ws, "J3:K3", "GREIGE")
        ws["J4"] = "START"; style_cell(ws["J4"], bold=True)
        ws["K4"] = "END"; style_cell(ws["K4"], bold=True)

        # PROCESS
        merge_and_style(ws, "L3:R3", "PROCESS")
        process_sub = ["FOB REC", "START DATE", "END DATE", "RCV QTY", "BAL QTY", "PROD ISSUE QTY", "REMARKS"]
        for i, title in enumerate(process_sub, start=12):
            cell = ws.cell(row=4, column=i, value=title)
            style_cell(cell, bold=True)

        # PO NO
        merge_and_style(ws, "S3:S4", "PO NO")

        # Data Rows
        for r_idx, row in enumerate(rows, start=5):
            row_data = [
                row['STYLE_NO'],
                row['ORDER_NO'],
                row.get('Prod_Start_Date').strftime("%d-%b-%Y") if row.get('Prod_Start_Date') else '',
                row.get('Ex_Factory_Date').strftime("%d-%b-%Y") if row.get('Ex_Factory_Date') else row['DELIVERY_DATE'].strftime("%d-%b-%Y"),
                row['ITEM_CODE'],
                row['ORDER_COLOR'],
                row['NO_OF_PCS'],
                row['REQ_QTY'],
                row.get('Greige_Start_Date').strftime("%d-%b-%Y") if row.get('Greige_Start_Date') else '',
                row.get('Greige_End_Date').strftime("%d-%b-%Y") if row.get('Greige_End_Date') else '',
                row.get('FOB_Rcv_Date').strftime("%d-%b-%Y") if row.get('FOB_Rcv_Date') else '',
                row.get('Process_Start_Date').strftime("%d-%b-%Y") if row.get('Process_Start_Date') else '',
                row.get('Process_End_Date').strftime("%d-%b-%Y") if row.get('Process_End_Date') else '',
                row['RECEIVE_QTY'],
                row['Balance_Qty'],
                row['PROD_ISSUE_QTY'],
                row.get('Saved_Remarks'),
                row['PO_NO']
            ]
            for c_idx, val in enumerate(row_data, start=2):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                style_cell(cell)

        # Adjust widths and row heights
        column_widths = [11, 11, 10, 10, 20, 15, 8, 10, 10, 10, 10, 10, 10, 10, 10, 15, 12, 11]
        for i, width in enumerate(column_widths, start=2):
            ws.column_dimensions[get_column_letter(i)].width = width

        ws.row_dimensions[1].height = 25
        ws.row_dimensions[2].height = 22
        ws.row_dimensions[3].height = 25
        ws.row_dimensions[4].height = 30

    # === Save and return ===
    wb.save(excel_buffer)
    excel_buffer.seek(0)
    return excel_buffer