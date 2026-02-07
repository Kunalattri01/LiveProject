from django.views import View
from django.shortcuts import render , redirect
from django.db import connection, connections
from datetime import datetime, date
from Database.models import GlobalPermissions
from django.db.models import F
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from UserInterface.utils import Export_Excel
from Database.models import *

class SamplingSummaryView(View):
    def get(self,request):
        
        saved_cmt_count = ''
        buyer_name = '',
        style_no = '',
        Dev_Code = '',
        is_selected = '',
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values('buyer_code',
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        dropdown_orderGrp = OrderGroup.objects.filter(active=True).values('order_group_code','order_group_name')
            
        buyer_code_list = tuple(row['buyer_code'] for row in dropdown_buyer)
        buyer_code_str = ', '.join(f"'{buyer}'" for buyer in buyer_code_list)
        
        today = datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        ReportView = request.GET.get('view') or 'BuyerWise'
        SelectedDev = request.GET.get('dev_code')
        buyer_code = request.GET.get('buyer_code') or ''
        order_grp = request.GET.get('order_grp') or ''
        
        if ReportView == 'BuyerWise':
            
            tr_head = ['S No', 'Final Pic', 'Dev Code', 'Buyer Name', 'Style No', 'Existing Style', 'Order Grp',
                        'Design Type', 'Sample Type', 'Quantity', 'Is Selected', 'Selection Date',  'Program Rcv Date', 'Target Submission Date', 'Ready Target Date', 'Ready Date', 
                        'Cloth Source', 'Designers', 'EmpName', 'Entry Date']
            
        elif ReportView == 'MerchantWise':
            
            tr_head = []
        
            
        with connections['PAYROLL'].cursor() as cursor:
            
            sql = f"""Select * From employee Where des_code IN(26,121,128,131,29,2,110)"""
            cursor.execute(sql)
            designers_data = [{cursor.description[i][0] :  value  for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
            
        with connection.cursor() as cursor:
                                
            if ReportView == 'BuyerWise':
                
                sql_report = f""" 
                                Select D.Dev_Code, D.Buyer_Code, B.Buyer_Name,
                                    CASE 
                                        WHEN D.Booking_Type = 'F' THEN 'FRESH'
                                        ELSE 'OPTION-' + SUBSTRING(D.Booking_Type, 4, LEN(D.Booking_Type))
                                    END AS Booking_Type,

                                    ISNULL(D.Existing_Style, '') AS Existing_Style, D.Style_No, D.Shell_Fab_Qlty, D.Lining_Fab_Qlty, 
                                    D.Quantity, D.Program_Rcv_Date, D.Buyer_Comment, D.Ishman_Comment,

                                    CASE 
                                        WHEN D.Design_Type = 'TP' THEN 'Tech Pack'
                                        WHEN D.Design_Type = 'GEN' THEN 'ShowRoom Sample'
                                        ELSE 'Selected In House' 
                                    END AS Design_Type,

                                    D.Order_Group, O.Order_Group_Name as Grp_Name, CASE WHEN D.Is_Selected = 0 then 'NO' else 'YES' END AS Is_Selected, D.Selection_Date ,D.Target_Submission_Date, 
                                    D.Ready_Target_Date, D.Ready_Date, D.Courier_Date, D.Tracking_No, D.Designers, D.Panel_Code, D.Has_Counter, 
                                    ISNULL(D.Cloth_Source, '') as Cloth_Source, D.Final_Garment_Pic as Final_Pic, UPPER(E.EmpName) AS EmpName, D.Entry_Date
                                    ---, P.Process_Type, P.Send_Date, P.Rcv_Date

                                    from Design_Dt D
                                    JOIN Buyer_Mt B on D.Buyer_Code = B.Buyer_Code
                                    JOIN OrderGroup O on D.Order_Group = O.Order_Group_Code
                                    JOIN EmployeeDetails E on D.Entry_By = E.EmpCode
                                    -- LEFT JOIN Design_Process P On D.Dev_Code = P.Dev_Code
                                    WHERE Is_Deleted = 0 AND
                                        CAST(D.Entry_Date AS DATE) between '{from_date}' and '{to_date}'
                                        AND (
                                            ('{buyer_code}' IS NOT NULL AND '{buyer_code}' <> '' AND D.Buyer_Code = '{buyer_code}')
                                            OR 
                                            ('{buyer_code}' IS NULL OR '{buyer_code}' = '' AND D.Buyer_Code IN ({buyer_code_str}))
                                        )
                                        AND (
                                            '{order_grp}' IS NULL OR '{order_grp}' = '' OR D.Order_Group = '{order_grp}'
                                        )
                                    Order By
                                        D.Program_Rcv_Date, D.Dev_Code
                            """
                            
                cursor.execute(sql_report)            
                report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
            elif ReportView == 'MerchantWise':
                
                cmt_count = """ Select Count(*) from Design_Summary_Comment where Dev_Code = %s """
                cursor.execute(cmt_count, (SelectedDev, ))
                saved_cmt_count = cursor.fetchone()
                
                if saved_cmt_count:
                    saved_cmt_count = saved_cmt_count[0]
                    

                sql_report = """ 
                        Select D.Dev_Code, D.Buyer_Code, B.Buyer_Name,
                            CASE 
                                WHEN D.Booking_Type = 'F' THEN 'FRESH'
                                ELSE 'OPTION-' + SUBSTRING(D.Booking_Type, 4, LEN(D.Booking_Type))
                            END AS Booking_Type,

                            ISNULL(D.Existing_Style, '') AS Existing_Style, D.Style_No, D.Shell_Fab_Qlty, D.Lining_Fab_Qlty, 
                            D.Quantity, D.Program_Rcv_Date, D.Buyer_Comment, D.Ishman_Comment,

                            CASE 
                                WHEN D.Design_Type = 'TP' THEN 'Tech Pack'
                                WHEN D.Design_Type = 'GEN' THEN 'ShowRoom Sample'
                                ELSE 'Selected In House' 
                            END AS Design_Type,

                            D.Order_Group, O.Order_Group_Name as Grp_Name, CASE WHEN D.Is_Selected = 0 then 'NO' else 'YES' END AS Is_Selected, D.Selection_Date ,D.Target_Submission_Date, 
                            D.Ready_Target_Date, D.Ready_Date, D.Courier_Date, D.Tracking_No, D.Designers, D.Panel_Code, D.Has_Counter, 
                            ISNULL(D.Cloth_Source, '') as Cloth_Source, UPPER(E.EmpName) AS EmpName, D.Entry_Date,
                            D.Final_Garment_Pic as Final_Pic, D.Rcv_Pic as Block_Img, D.Rcv_Pic5 as Cad_Img, D.Rcv_Pic2 as Fabric_Img, D.Rcv_Pic3 as Trims_Img, Rcv_Pic4 as Ex_process_Img
                            ,P.Process_Type, P.Send_Date, P.Rcv_Date, Pnl.Panel_Name

                            from Design_Dt D
                            JOIN Buyer_Mt B on D.Buyer_Code = B.Buyer_Code
                            LEFT JOIN OrderGroup O on D.Order_Group = O.Order_Group_Code
                            JOIN EmployeeDetails E on D.Entry_By = E.EmpCode
                            LEFT JOIN Design_Process P On D.Dev_Code = P.Dev_Code
                            LEFT JOIN Pannel_Mt Pnl On D.Panel_Code = Pnl.Panel_Code
                            WHERE 
                                D.Dev_Code = %s
                            Order By
                                D.Program_Rcv_Date, D.Dev_Code
                    """
                            
                cursor.execute(sql_report, (SelectedDev, ))            
                report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                
                if report_data:
                    
                    buyer_name = [row['Buyer_Name'] for row in report_data][0]
                    style_no = [row['Style_No'] for row in report_data][0]
                    Dev_Code = [row['Dev_Code'] for row in report_data][0]
                    is_selected = f"{report_data[0]['Is_Selected']} ({report_data[0]['Selection_Date'].strftime('%d-%b-%y') if report_data[0]['Selection_Date'] else '-'})"


            Courier_Date = [row['Courier_Date'] for row in report_data]
            if Courier_Date:
                Courier_Date = Courier_Date[0]
                
            Buyer_Submission_Date = [row['Target_Submission_Date'] for row in report_data]
            if Buyer_Submission_Date:
                Buyer_Submission_Date = Buyer_Submission_Date[0]
            
            
                
            current_date = datetime.now().date()
              
            for row in report_data:
                
                # ------------------ [ adding designers name ] ------------------
                design_code = str(row['Designers']).split(',')
                designer_names = ''
                for item in design_code:
                    for val in designers_data:
                        if int(item) == int(val['pay_code']):
                            designer_names += val['name'] + ', '
                designer_names = designer_names.rstrip(', ')
                row['designer_names'] = designer_names
                
                
                # ------------------ [ adding due codn ] ------------------
                ready_target_date = row['Ready_Target_Date']
                ready_date = row['Ready_Date']
                
                row['show_yellow'] = False  # default

                if isinstance(ready_target_date, date) and not ready_date:
                    delta = (ready_target_date - current_date).days
                    row['show_yellow'] = 0 <= delta <= 2
                
                
                
            if call := request.GET.get('call'):
                if call == 'get_Comments':
                    dev_code = request.GET.get('dev_code')
                    
                    if dev_code:
                        
                        sql_cmt = """ Select C.Dev_Code, C.Comment, E.EmpName, FORMAT(C.Entry_ON ,'dd-MMM-yy') as Entry_ON
                                        from Design_Summary_Comment C 
                                        JOIN EmployeeDetails E ON C.Entry_By = E.EmpCode
                                        where Dev_Code = %s """
                        cursor.execute(sql_cmt, (dev_code, ))
                        saved_cmt = [{cursor.description[i][0] :  value  for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = {
                            'saved_cmt': saved_cmt, 
                        }
                        return JsonResponse(context, safe=False)                        
                    
                    else:
                        return JsonResponse([], safe=False)
                    
                elif call == 'get_excel':
                    img_max_size = (90, 90)
                    cell_height = 80
                    cell_width = 30
                    
                    # try:
                    
                    img_index = [1]  # Adjust indexes to match your image columns

                    datas = [[idx + 1, row['Final_Pic'],row['Dev_Code'],row['Buyer_Name'],row['Style_No'],row['Existing_Style'],row['Grp_Name'], row['Design_Type'], row['Booking_Type'], row['Quantity'],
                                row['Is_Selected'],row['Selection_Date'].strftime('%d-%b-%y') if row['Selection_Date'] else '',row['Program_Rcv_Date'].strftime('%d-%b-%y') if row['Program_Rcv_Date'] else '',
                                row['Target_Submission_Date'].strftime('%d-%b-%y') if row['Target_Submission_Date'] else '',row['Ready_Target_Date'].strftime('%d-%b-%y') if row['Ready_Target_Date'] else '',
                                row['Ready_Date'].strftime('%d-%b-%y') if row['Ready_Date'] else '',row['Cloth_Source'],row['designer_names'],row['EmpName'],
                                row['Entry_Date'].strftime('%d-%b-%y')] for idx, row in enumerate(report_data)]
                    
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, tr_head, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
                    return response

                    # except Exception as e:
                    #     return JsonResponse({"error": str(e)})
            

        if ReportView == 'MerchantWise':
            
            image_grp = {}
            sample_grp = {}
            buyer_grp = {}
            fabric_grp = {}
            process_grp = {
                'Process_Details': []
            }
            deadline_grp = {}
            entry_grp = {}
            
            for row in report_data:
                
                # image_grp['Images'] = [ row['Final_Pic'], row['Block_Img'], row['Cad_Img'], row['Fabric_Img'], row['Trims_Img'], row['Ex_process_Img'] ]
                
                image_grp['Images'] = [
                    {'key': 'Final_Pic', 'path': row['Final_Pic']},
                    {'key': 'Block_Img', 'path': row['Block_Img']},
                    {'key': 'Cad_Img', 'path': row['Cad_Img']},
                    {'key': 'Fabric_Img', 'path': row['Fabric_Img']},
                    {'key': 'Trims_Img', 'path': row['Trims_Img']},
                    {'key': 'Ex_process_Img', 'path': row['Ex_process_Img']}
                ]

                
                sample_grp['Style/Sample Details'] = [{
                    'Buyer Name' : row['Buyer_Name'],
                    'Style No' : row['Style_No'],
                    'Existing Style (if any)' : row['Existing_Style'],
                    'Grp Name' : row['Grp_Name'],
                    'Booking Type' : row['Booking_Type'],
                    'Design Type' : row['Design_Type'],
                    'Qty' : row['Quantity'],
                    'Panel (if used)' : row['Panel_Name'],
                    'Selection': f"{row['Is_Selected']} ( {row['Selection_Date'].strftime('%d-%b-%y') if row['Selection_Date'] else '-'} )",
                    'Buyer Comment' : row['Buyer_Comment'],
                }]
                
                buyer_grp['Buyer_Dates'] = [{
                    # 'Buyer_Name' : row['Buyer_Name'],
                    'Program Rcv Date' : row['Program_Rcv_Date'],
                    'Target_Submission_Date' : row['Target_Submission_Date'],
                    # 'Buyer Comment' : row['Buyer_Comment'],
                    # 'Block_Img' : row['Block_Img'],
                }]
                
                fabric_grp['Fabric'] = [{
                    'Shell Fab Qlty' : row['Shell_Fab_Qlty'],
                    'Lining Fab Qlty' : row['Lining_Fab_Qlty'],
                    'Cloth Source' : row['Cloth_Source'],
                }]
                
                process_grp['Process_Details'].append({
                    'Process_Type': row['Process_Type'],
                    'Send_Date': row['Send_Date'],
                    'Rcv_Date': row['Rcv_Date'],
                })
                
                deadline_grp['Deadline & Comments'] = [{
                    'Ready_Target_Date' : row['Ready_Target_Date'],
                    'Ready_Date' : row['Ready_Date'],
                    'Courier' : f"{row['Courier_Date'].strftime('%d-%b-%y') if row['Courier_Date'] else '-' } ( {row['Tracking_No']} )" if row['Courier_Date'] and row['Tracking_No'] else 'Not Courier Yet',
                    'Ishman Comment' : row['Ishman_Comment'],
                }]
                
                entry_grp['Entry Dtls'] = [{
                    'Designer & Merchant' :  f"{row['EmpName']} | {row['designer_names']}" if row['EmpName'] != row['designer_names'] else row['EmpName'] or row['designer_names'],
                    'Entry By' : row['EmpName'],
                    'Entry Date' : row['Entry_Date'],
                }]
                
                report_data = {
                    **image_grp,
                    **sample_grp,
                    **buyer_grp,
                    **fabric_grp,
                    **process_grp,
                    **deadline_grp,
                    **entry_grp
                }
            
        search_indices = list(range(len(tr_head)))
        
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'first_report': True,
            'second_report': True,
            'color_filters': True,
            'dropdown_buyer': dropdown_buyer,
            'report_data': report_data,
            'tr_head': tr_head,
            'search_indices' : search_indices,
            'current_date' : today.date(),
            'Courier_Date': Courier_Date,
            'Buyer_Submission_Date': Buyer_Submission_Date,
            'from_date': from_date,
            'to_date': to_date,
            'saved_cmt_count': saved_cmt_count,
            'ReportView': ReportView,
            'buyer_name': buyer_name,
            'style_no': style_no,
            'Dev_Code': Dev_Code,
            'is_selected': is_selected,
            'dropdown_orderGrp': dropdown_orderGrp,
            'today': date.today()
        }
        return render(request,'sampling_summary.html',context)
    
    def post(self,request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        dev_code = request.GET.get('dev_code') or 'DEV/240225/247'
        comment = request.POST.get('remarks')
        
        if dev_code and comment:
            
            with connection.cursor() as cursor:
                sql_insert = """ Insert into Design_Summary_Comment (Dev_Code, Comment, Entry_By, Entry_On) Values(%s, %s, %s, %s) """
                cursor.execute(sql_insert, (dev_code, comment, entry_by, entry_on))
                
                messages.success(request, 'Remark has been saved successfully')
        
        return redirect(request.get_full_path())