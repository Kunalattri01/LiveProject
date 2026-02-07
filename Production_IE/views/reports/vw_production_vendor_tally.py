from django.views import View
from django.shortcuts import redirect, render
from django.db import connection
from django.http import JsonResponse , HttpResponse
from collections import defaultdict
from datetime import date
import openpyxl
from io import BytesIO
from openpyxl.styles import Font, Alignment, Border, Side, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.cell.cell import MergedCell

class ProductionVendorTallyView(View):
    def get(self, request):
        
        # Status = request.GET.get('status')
        Style_No = request.GET.get('style_no')
        Order_No = request.GET.get('order_no')
        Vendor_Code = request.GET.get('vendor_code')
        Process = request.GET.get('process_code')
        
        with connection.cursor() as cursor:
            if call:= request.GET.get('call'):
                if call == 'get_Style':
                    Style_Status = request.GET.get('Status')
                    
                    if Style_Status: 
                        sql_style = """ select DISTINCT I.Style_No from Production_Issue_SZ_Mt I 
                                            JOIN appsdata.dbo.order_st_mt O ON I.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO 
                                            WHERE O.SHIPPED_STATUS = %s  """
                            
                        cursor.execute(sql_style,(Style_Status, ))
                        dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        return JsonResponse(dropdown_style ,safe = False)
                    
                elif call == 'get_order':
                    StyleNo = request.GET.get('StyleNo')
                    
                    if StyleNo:
                        sql_order = """ Select DISTINCT Order_No from Production_Issue_SZ_Mt where Style_No = %s """
                            
                        cursor.execute(sql_order,(StyleNo, ))
                        dropdown_order =  [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                        return JsonResponse(dropdown_order ,safe = False)
                    
                elif call == 'get_vend_pro':
                    StyleNo = request.GET.get('StyleNo')
                    OrderNo = request.GET.get('OrderNo')
                    
                    if StyleNo and OrderNo:
                        
                        sql_vendor = """ select DISTINCT I.Vendor_Code, V.VENDOR_NAME from Production_Issue_SZ_Mt I 
                                            JOIN appsdata.dbo.APVENDOR_MT V on I.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = V.VENDOR_CODE
                                            where I.Style_No = %s and I.Order_No = %s """
                                            
                        cursor.execute(sql_vendor,(StyleNo, OrderNo))
                        dropdown_vendor =  [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        sql_process = """ Select DISTINCT I.Process_Id, P.Process_Type_Name as Process_Name from Production_Issue_SZ_Mt I
                                            JOIN ProcessType P on I.Process_Id = P.Code_Id
                                            where I.Style_No = %s and I.Order_No = %s """
                                            
                        cursor.execute(sql_process,(StyleNo, OrderNo))
                        dropdown_process =  [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = { 'dropdown_vendor' : dropdown_vendor, 'dropdown_process' : dropdown_process }

                        return JsonResponse(context ,safe = False)
                    
            sql_report = """ select I.Vendor_Code, A.VENDOR_NAME, I.Process_Id, P.Process_Type_Name as Process_Name, I.Issue_No, I.Issue_Date, SUM(D.Issue_Qty) as Issue_Qty, 
                                CASE 
                                    WHEN I.ISSUE_TYPE = 'F' THEN 'FRESH' 
                                    WHEN I.ISSUE_TYPE = 'A' THEN 'ALTER'
                                    ELSE 'NA'
                                END as ISSUE_TYPE,
                                R.Rcv_No, R.Rcv_Date, R.Total_Rcv_Qty as Rcv_Qty,
                                CASE
                                    WHEN R.Rcv_Type = 'F' THEN 'FRESH'
                                    WHEN R.Rcv_Type = 'FR' THEN 'FRESH REJECT'
                                    WHEN R.Rcv_Type = 'A' THEN 'ALTER'
                                    WHEN R.Rcv_Type = 'AR' THEN 'ALTER REJECT'
                                    WHEN R.Rcv_Type = 'R' THEN 'RETURN'
                                    ELSE NULL
                                END as Rcv_Type
                            from Production_Issue_SZ_Mt I 
                            JOIN Production_Issue_SZ_Dt D on I.Issue_No = D.Issue_No
							JOIN appsdata.dbo.APVENDOR_MT A on I.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = A.VENDOR_CODE
							JOIN ProcessType P on I.Process_Id = P.Code_Id
                            LEFT JOIN Production_Receive_SZ_Mt R ON I.Issue_No = R.Issue_No and I.Vendor_Code = R.Vendor_Code and I.Process_Id = R.Process_Id
                            -- LEFT JOIN Production_Receive_SZ_Dt Dt ON R.Rcv_No = Dt.Rcv_No
                            where I.Style_No = %s and I.Order_No = %s
                            AND (%s = '' OR I.Vendor_Code = %s)
                            AND (%s = '' OR I.Process_Id = %s)
                            group by I.Vendor_Code, A.VENDOR_NAME, I.Process_Id, P.Process_Type_Name, I.Issue_No, I.Issue_Date, I.ISSUE_TYPE, R.Rcv_No, R.Rcv_Date, R.Rcv_Type, R.Total_Rcv_Qty """       
                    
            cursor.execute(sql_report, (Style_No, Order_No, Vendor_Code, Vendor_Code, Process, Process))
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if Style_No and Order_No and Vendor_Code and Process:
                
                brief_sql = """ select  I.Issue_No, I.Total_Issue_Qty AS ISSUE_QTY, I.Issue_Type, R.Total_Rcv_Qty AS RCV_QTY, R.Rcv_Type, I.Total_Issue_Qty - R.Total_Rcv_Qty as Bal_Qty
                                    from Production_Issue_SZ_Mt I
                                    LEFT JOIN Production_Receive_SZ_Mt R ON I.Issue_No = R.Issue_No
                                    where I.Style_No = %s and I.Order_No = %s and I.Vendor_Code = %s  and I.Process_Id = %s """
                                    
                cursor.execute(brief_sql, (Style_No, Order_No, Vendor_Code, Process))
                brief_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]                                                
                
            cursor.close()   
            
        issue_data = {}

        for row in report_data:
            vendor = row['VENDOR_NAME']
            process = row['Process_Name']
            issue_no = row['Issue_No']

            issue_data.setdefault(vendor, {})
            issue_data[vendor].setdefault(process, [])

            # Check if issue already exists in list
            if not any(d['Issue_No'] == issue_no for d in issue_data[vendor][process]):
                issue_data[vendor][process].append({
                    'Issue_No': issue_no,
                    'Issue_Date': row['Issue_Date'],
                    'Issue_Qty': row['Issue_Qty'],
                    'ISSUE_TYPE': row['ISSUE_TYPE'],
                })

        rcv_data = {}
        
        for row in report_data:
            vendor = row['VENDOR_NAME']
            process = row['Process_Name']
            
            if row['Rcv_No']:
                if vendor not in rcv_data:
                    rcv_data[vendor] = {}
                    
                if process not in rcv_data[vendor]:
                    rcv_data[vendor][process] = []
                    
                rcv_data[vendor][process].append({
                    'Issue_No': row['Issue_No'],
                    'Rcv_No': row['Rcv_No'],
                    'Rcv_Date': row['Rcv_Date'],
                    'Rcv_Qty': row['Rcv_Qty'],
                    'Rcv_Type': row['Rcv_Type']
                }) 
        
        combined_data = {}

        # Get all unique vendors and processes from both datasets
        vendors = set(issue_data.keys()) | set(rcv_data.keys())

        for vendor in vendors:
            combined_data[vendor] = {}

            # Get all processes for the vendor from both issue and rcv data
            processes = set(issue_data.get(vendor, {}).keys()) | set(rcv_data.get(vendor, {}).keys())

            for process in processes:
                combined_data[vendor][process] = {
                    'issue_data': issue_data.get(vendor, {}).get(process, []),
                    'rcv_data': rcv_data.get(vendor, {}).get(process, [])
                }


        summary_data = []
        seen_issue = set()

        if Style_No and Order_No and Vendor_Code and Process:
            for row in brief_data:
                issue_no   = row['Issue_No']
                issue_type = row['Issue_Type']
                rcv_type   = row['Rcv_Type']

                issue_qty  = row.get('ISSUE_QTY', 0) or 0
                rcv_qty    = row.get('RCV_QTY',   0) or 0

                for acc in summary_data:
                    if acc['Issue_Type'] == issue_type:
                        break
                else:
                    acc = {
                        'Issue_Type'  : issue_type,
                        'Fresh_Issues': 0, 'Alter_Issues': 0,
                        'Fresh_Rcv'   : 0, 'Alter_Rcv'   : 0,
                        'Rejected'    : 0, 'Return'      : 0,
                        'Balance'     : 0
                    }
                    summary_data.append(acc)

                key = (issue_no, issue_type)
                if key not in seen_issue:
                    if issue_type == 'F':
                        acc['Fresh_Issues'] += issue_qty
                    elif issue_type == 'A':
                        acc['Alter_Issues'] += issue_qty
                    seen_issue.add(key)

                if rcv_type == 'F':
                    acc['Fresh_Rcv'] += rcv_qty
                elif rcv_type == 'A':
                    acc['Alter_Rcv'] += rcv_qty
                elif rcv_type in ('FR', 'AR'):
                    acc['Rejected']  += rcv_qty
                elif rcv_type == 'R':
                    acc['Return']    += rcv_qty

        for acc in summary_data:
            acc['Balance'] = (
                acc['Fresh_Issues'] + acc['Alter_Issues']
                - (acc['Fresh_Rcv'] + acc['Alter_Rcv'] + acc['Rejected'] + acc['Return'])
            )
            
# ------------------ [ For Multiple Sheet ] ---------------------
        # if request.GET.get("export") == "xlsx":
        #     wb = openpyxl.Workbook()
        #     wb.remove(wb.active)                       # no default sheet

        #     def add_sheet(title, headers):
        #         ws = wb.create_sheet(title)
        #         ws.append(headers)
        #         for cell in ws[1]:
        #             cell.font = Font(bold=True)
        #             cell.alignment = Alignment(horizontal="center")
        #         return ws

        #     issue_ws   = add_sheet("Issue Data",
        #                            ["Vendor", "Process", "Issue No",
        #                             "Issue Date", "Qty", "Issue Type"])

        #     receive_ws = add_sheet("Receive Data",
        #                            ["Vendor", "Process", "Receive No",
        #                             "Received Against", "Receive Date",
        #                             "Qty", "Receive Type"])

        #     summary_ws = add_sheet("Summary Data",
        #                            ["Issue Type", "Fresh Issues", "Alter Issues",
        #                             "Fresh Rcv", "Alter Rcv", "Rejected",
        #                             "Return", "Balance"])

        #     # 1‑A. Fill Issue & Receive sheets
        #     for vendor, processes in combined_data.items():
        #         for proc, block in processes.items():
        #             for row in block["issue_data"]:
        #                 issue_ws.append(
        #                     [vendor, proc,
        #                      row["Issue_No"],
        #                      row["Issue_Date"].strftime("%d-%b-%y")
        #                      if row["Issue_Date"] else "",
        #                      row["Issue_Qty"],
        #                      row["ISSUE_TYPE"]]
        #                 )

        #             for row in block["rcv_data"]:
        #                 receive_ws.append(
        #                     [vendor, proc,
        #                      row["Rcv_No"]    or "",
        #                      row["Issue_No"]  or "",
        #                      row["Rcv_Date"].strftime("%d-%b-%y")
        #                      if row["Rcv_Date"] else "",
        #                      row["Rcv_Qty"]   or "",
        #                      row["Rcv_Type"]]
        #                 )

        #     # 1‑B. Fill Summary sheet (only present when all four filters selected)
        #     for s in summary_data:
        #         summary_ws.append(
        #             [s["Issue_Type"],
        #              s["Fresh_Issues"], s["Alter_Issues"],
        #              s["Fresh_Rcv"],   s["Alter_Rcv"],
        #              s["Rejected"],    s["Return"],
        #              s["Balance"]]
        #         )

        #     # 1‑C. Stream workbook to browser
        #     buf = BytesIO()
        #     wb.save(buf)
        #     buf.seek(0)

        #     fname = f"vendor_tally_{date.today():%Y%m%d}.xlsx"
        #     return HttpResponse(
        #         buf.getvalue(),
        #         content_type=(
        #             "application/vnd.openxmlformats-officedocument."
        #             "spreadsheetml.sheet"
        #         ),
        #         headers={"Content-Disposition": f'attachment; filename=\"{fname}\"'},
        #     )
# ------------------ [ End Multiple Sheet ] ---------------------     
        
        
        if request.GET.get("export") == "xlsx":
            
            # ─── basic styles ───
            thin   = Side(style="thin", color="000000")
            border = Border(top=thin, left=thin, right=thin, bottom=thin)

            header_fill  = PatternFill("solid", fgColor="BDD7EE")   # blue
            vendor_fill  = PatternFill("solid", fgColor="D9D2FF")   # purple
            process_fill = PatternFill("solid", fgColor="FFF599")   # yellow

            bold  = Font(bold=True)
            align = Alignment(horizontal="center")

            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Vendor Tally"
            row = 1

            # ─── helpers ──────────────────────────────────────────────
            def merged_banner(text, fill, size=12):
                """Merged row spanning 9 columns with background fill."""
                nonlocal row
                ws.merge_cells(start_row=row, start_column=1, end_row=row, end_column=9)
                cell = ws.cell(row, 1, text)
                cell.font = Font(bold=True, size=size)
                cell.alignment = align
                cell.fill = fill
                cell.border = border
                row += 1

            def header(cols):
                nonlocal row
                ws.append(cols)
                for cell in ws[row]:
                    cell.font = bold
                    cell.alignment = align
                    cell.fill = header_fill
                    cell.border = border
                row += 1

            def add_row(vals, issue_side=True):
                """Add one combined row (issue + receive)."""
                nonlocal row
                ws.append(vals)
                for idx, cell in enumerate(ws[row], start=1):
                    cell.border = border
                    # red for Issue No, green for Receive No (optional)
                    if issue_side and idx == 1:
                        cell.font = Font(color="C00000", bold=True)
                    if idx == 5:  # Receive No column index (5th in 1‑based list)
                        cell.font = Font(color="006100", bold=True)
                row += 1

            def blank():
                nonlocal row
                row += 1

            # ─── A. report filters ───────────────────────────────────
            merged_banner("Report Filters", header_fill, size=11)
            # header(["Parameter", "Value"])
            add_row(["Style No",   Style_No   or ""],  issue_side=False)
            add_row(["Order No",   Order_No   or ""],  issue_side=False)
            # add_row(["Vendor Code",Vendor_Code or ""], issue_side=False)
            # add_row(["Process",    Process    or ""],  issue_side=False)
            blank()

            # ─── B. data section (vendor ▸ process ▸ combined table) ─
            TABLE_HEADER = [
                "Issue No", "Issue Date", "Qty", "Issue Type",
                "Receive No", "Received against", "Receive Date", "Qty", "Receive Type",
            ]

            for vendor, procs in combined_data.items():
                merged_banner(vendor, vendor_fill)           # purple vendor bar

                for proc_name, block in procs.items():
                    merged_banner(proc_name, process_fill, size=11)  # yellow process bar
                    header(TABLE_HEADER)

                    # Build a map Issue_No → [receive rows]
                    recv_map = {}
                    for rc in block["rcv_data"]:
                        recv_map.setdefault(rc["Issue_No"], []).append(rc)

                    for it in block["issue_data"]:
                        issue_key = it["Issue_No"]
                        recvs = recv_map.get(issue_key, []) or [None]  # ensure at least one row

                        # first row: show issue + first receive (or blanks)
                        rc = recvs[0]
                        add_row([
                            it["Issue_No"],
                            it["Issue_Date"].strftime("%d-%b-%y") if it["Issue_Date"] else "",
                            it["Issue_Qty"],
                            it["ISSUE_TYPE"],
                            rc["Rcv_No"] if rc else "",
                            rc["Issue_No"] if rc else "",
                            rc["Rcv_Date"].strftime("%d-%b-%y") if rc and rc["Rcv_Date"] else "",
                            rc["Rcv_Qty"] if rc else "",
                            rc["Rcv_Type"] if rc else "",
                        ])

                        # subsequent receive rows: blank issue side
                        for rc in recvs[1:]:
                            add_row([
                                "", "", "", "",
                                rc["Rcv_No"],
                                rc["Issue_No"],
                                rc["Rcv_Date"].strftime("%d-%b-%y") if rc["Rcv_Date"] else "",
                                rc["Rcv_Qty"],
                                rc["Rcv_Type"],
                            ], issue_side=False)
                    blank()

            for idx, col in enumerate(ws.columns, start=1):
                vals = [
                    str(c.value or "")
                    for c in col
                    if not isinstance(c, MergedCell)
                ]
                if vals:
                    ws.column_dimensions[get_column_letter(idx)].width = max(len(v) for v in vals) + 3

            buf = BytesIO()
            wb.save(buf)
            buf.seek(0)

            fname = f"vendor_tally_{date.today():%Y%m%d}.xlsx"
            return HttpResponse(
                buf.getvalue(),
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                headers={"Content-Disposition": f'attachment; filename=\"{fname}\"'},
            )




        


        context = {
            'base_rights': request.base_rights,
            'summary_data': summary_data,
            'report_data': combined_data,
        }
        
        return render(request,'reports/production_vendor_tally.html',context)
    
    def post(self, request):
        return redirect('ProductionVendorTallyPage')