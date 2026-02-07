from io import BytesIO
from openpyxl import Workbook
from openpyxl.drawing.image import Image as OpenpyxlImage
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from PIL import ImageOps, Image as PILImage
import os
from openpyxl.utils import get_column_letter

def Export_Excel(data, header, image_indixes=None, filename="Report.xlsx", max_size=(80, 80), img_cell_height=200, img_cell_width=70, merge_cells=None, title=None):
    """
        Export data with optional embedded images into Excel.

        :param data: List of row data (list of lists). Titles (section headers) should be lists with one element.
        :param header: List of column headers.
        :param image_indexes: List of column indexes that contain image paths.
        :param filename: Name of the Excel file to save.
        :param max_size: Maximum size of the embedded images.
        :param title: Optional main title to be displayed above the header (merged across columns).
    """
    excel_buffer = BytesIO()
    wb = Workbook()
    ws = wb.active
    ws.title = "Sheet1"

    # Styles
    header_font = Font(bold=True, color="FFFFFF")
    section_font = Font(bold=True, size=12)
    title_font = Font(bold=True, size=14)
    cell_bg = PatternFill("solid", fgColor="4F81BD")
    section_fill = PatternFill("solid", fgColor="D9D9D9")
    center_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    thin_border = Border(
        left=Side(style='thin'),
        right=Side(style='thin'),
        top=Side(style='thin'),
        bottom=Side(style='thin')
    )

    IMAGE_COLUMNS = image_indixes or []
    current_row = 1  # Start from first row

    # === Main Title Row ===
    if title:
        total_columns = len(header)
        start_col_letter = get_column_letter(1)
        end_col_letter = get_column_letter(total_columns)
        ws.merge_cells(f"{start_col_letter}{current_row}:{end_col_letter}{current_row}")
        cell = ws[f"{start_col_letter}{current_row}"]
        cell.value = title
        cell.font = title_font
        cell.alignment = center_alignment
        cell.fill = section_fill
        ws.row_dimensions[current_row].height = 30
        current_row += 1

    # === Column Headers ===
    ws.append(header)
    for cell in ws[current_row]:
        cell.font = header_font
        cell.fill = cell_bg
        cell.alignment = center_alignment
        cell.border = thin_border
    current_row += 1

    # === Data Rows ===
    for row_data in data:
        if isinstance(row_data, list) and len(row_data) == 1:
            # Section title (e.g., "Absent", "Late") — merge full width
            title_text = row_data[0]
            start_col_letter = get_column_letter(1)
            end_col_letter = get_column_letter(len(header))
            ws.merge_cells(f"{start_col_letter}{current_row}:{end_col_letter}{current_row}")
            cell = ws[f"{start_col_letter}{current_row}"]
            cell.value = title_text
            cell.font = section_font
            cell.alignment = center_alignment
            cell.fill = section_fill
            ws.row_dimensions[current_row].height = 25
            current_row += 1
            continue

        # Regular data row (with possible image columns)
        clean_row = []
        for col_index, value in enumerate(row_data):
            clean_row.append("" if col_index in IMAGE_COLUMNS else value)

        ws.append(clean_row)

        # Add image(s)
        for img_index in IMAGE_COLUMNS:
            img_rel_path = row_data[img_index]
            try:
                if not img_rel_path:
                    continue
                img_abs_path = os.path.join("assets", "static", "media", *img_rel_path.split('/'))
                if os.path.exists(img_abs_path):
                    with PILImage.open(img_abs_path) as img:
                        img = ImageOps.exif_transpose(img)
                        img.thumbnail(max_size)

                        img_buffer = BytesIO()
                        img.save(img_buffer, format="PNG")
                        img_buffer.seek(0)

                        img_excel = OpenpyxlImage(img_buffer)
                        col_letter = get_column_letter(img_index + 1)
                        ws.add_image(img_excel, f"{col_letter}{current_row}")
                        ws.row_dimensions[current_row].height = img_cell_height
                        ws.column_dimensions[col_letter].width = img_cell_width
            except Exception as e:
                print(f"Error inserting image in row {current_row}: {e}")
        current_row += 1

    # === Borders & Alignment ===
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
        for cell in row:
            if cell.value is not None:
                cell.border = thin_border
                cell.alignment = center_alignment

    # === Merge additional cells if provided ===
    if merge_cells:
        for col_index, merge_ranges in merge_cells.items():
            col_letter = get_column_letter(col_index + 1)
            for start_row, end_row in merge_ranges:
                try:
                    ws.merge_cells(f"{col_letter}{start_row}:{col_letter}{end_row}")
                except Exception as e:
                    print(f"Error merging cells in column {col_index}, rows {start_row}-{end_row}: {e}")

    wb.save(excel_buffer)
    excel_buffer.seek(0)
    return excel_buffer






















# from io import BytesIO
# from openpyxl import Workbook
# from openpyxl.drawing.image import Image as OpenpyxlImage
# from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
# from PIL import ImageOps, Image as PILImage
# import os
# from openpyxl.utils import get_column_letter

# def Export_Excel(data, header, image_indixes=None, filename="Report.xlsx", max_size=(80, 80), img_cell_height = 200, img_cell_width = 70, merge_cells=None):
#     """
#         Export data with optional embedded images into Excel.

#         :param data: List of row data (list of lists).
#         :param header: List of column headers.
#         :param image_indexes: List of column indexes that contain image paths.
#         :param filename: Name of the Excel file to save.
#         :param max_size: Maximum size of the embedded images.
#     """
#     # Create an in-memory buffer to store the Excel file
#     excel_buffer = BytesIO()

#     wb = Workbook()
#     ws = wb.active
#     ws.title = "Sheet1"
    
#     # Header Styling 
#     header_font = Font(bold=True, color="FFFFFF")
#     cell_bg = PatternFill("solid", fgColor="4F81BD")
#     center_alignment = Alignment(horizontal="center", vertical="center",wrap_text=True)
#     thin_border = Border(
#         left=Side(style='thin'),
#         right=Side(style='thin'),
#         top=Side(style='thin'),
#         bottom=Side(style='thin')
#     )
    
#     IMAGE_COLUMNS = image_indixes or []

#     # Write header
#     ws.append(header)
#     for cell in ws[1]:
#         cell.font = header_font
#         cell.fill = cell_bg
#         cell.alignment = center_alignment
#         cell.border = thin_border
        
#     for row_index, row_data in enumerate(data, start=2):
#         # Build a row without the image paths (leave them blank for now)
#         clean_row = []
#         for col_index, value in enumerate(row_data):
#             if col_index in IMAGE_COLUMNS:
#                 clean_row.append("")  # Leave empty, we'll insert the image
#             else:
#                 clean_row.append(value)
#         ws.append(clean_row)

#         # Insert images
#         for img_index in IMAGE_COLUMNS:
#             img_rel_path = row_data[img_index]
            
#             try:
#                 if not img_rel_path:
#                     continue

#                 img_abs_path = os.path.join("assets", "static", "media", *img_rel_path.split('/'))

#                 if os.path.exists(img_abs_path):
#                     with PILImage.open(img_abs_path) as img:
#                         img = ImageOps.exif_transpose(img)  # Correct orientation
#                         img.thumbnail(max_size)
#                         # temp_path = f"temp_image_{row_index}_{img_index}.png"
#                         # img.save(temp_path)

#                         # img_excel = OpenpyxlImage(temp_path)
#                         # col_letter = get_column_letter(img_index + 1)
#                         # ws.add_image(img_excel, f"{col_letter}{row_index}")
                        
#                         # ws.row_dimensions[row_index].height = img_cell_height  # Adjust height as needed
#                         # col_letter = get_column_letter(img_index + 1)
#                         # ws.column_dimensions[col_letter].width = img_cell_width  # adjust width as needed
                        
#                         img_buffer = BytesIO()
#                         img.save(img_buffer, format="PNG")
#                         img_buffer.seek(0)

#                         img_excel = OpenpyxlImage(img_buffer)
#                         col_letter = get_column_letter(img_index + 1)
#                         ws.add_image(img_excel, f"{col_letter}{row_index}")

#                         ws.row_dimensions[row_index].height = img_cell_height
#                         ws.column_dimensions[col_letter].width = img_cell_width

                        
#             except Exception as e:
#                 print(f"Error inserting image in row {row_index}: {e}")
    
#     # Apply borders and alignment to all cells including header
#     for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=ws.max_column):
#         for cell in row:
#             cell.border = thin_border
#             cell.alignment = center_alignment
            
#     if merge_cells:
#         for col_index, merge_ranges in merge_cells.items():
#             col_letter = get_column_letter(col_index + 1)
#             for start_row, end_row in merge_ranges:
#                 try:
#                     ws.merge_cells(f"{col_letter}{start_row}:{col_letter}{end_row}")
#                 except Exception as e:
#                     print(f"Error merging cells in column {col_index}, rows {start_row}-{end_row}: {e}")
                
#     wb.save(excel_buffer)

#     # Reset buffer position to the beginning
#     excel_buffer.seek(0)

#     return excel_buffer
