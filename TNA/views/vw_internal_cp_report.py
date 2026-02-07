from django.shortcuts import render, redirect
from django.views import View
from django.db import connections, connection
from django.db.models import F
from Database.models import *
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from datetime import date, datetime
from UserInterface.utils import Export_Excel

class InternalCpReportView(View):
    def get(self,request):
        
        buyer_code = request.GET.get("buyer_code")
        style_no = request.GET.get('style_no')
        order_no = request.GET.get('order_no')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name = F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        
         
        # ================================== [ Report Data ] ===========================
        with connections['APPSDATA'].cursor() as cursor:
                        
            sql_data = f""" select TRIM(s.Buyer_Code) as Buyer_Code, V.BUYER_NAME, S.STYLE_NO, S.ORDER_NO, M.ITEM_CODE, IM.Activity_Seq, ISNULL(IM.COLOR, '') AS COLOR, ISNULL(IM.FABRIC_TYPE,  '') AS FABRIC_TYPE
                                    ,CASE 
                                        WHEN IM.CP_Type='F' THEN 'FRESH'
                                        WHEN IM.CP_Type='R' THEN 'RESUBMISSION'
                                        WHEN IM.CP_Type='M' THEN 'MODIFIED BY BUYER'
                                        ELSE ''
                                    END AS FORMATTED_CP_TYPE
                                    ,IM.CP_Type as CP_TYPE
                                    ,IM.Activity_Code, ISNULL(IM.Inq_style_No, '') AS Inq_style_No, IM.Cut_Approval_Date
                                    ,ISNULL(upper(F.ACTIVITY_NAME), '') as ACTIVITY_NAME
                                    , O.MERCHANDISER
                                    ,(select COUNT(*) from MERCH_ORDER_COLOR_DT where order_no = s.order_no and PATT_ADJ_QUANTITY > 0) fabric_count
                                    ,(select Attached_Image from ISHMAN.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code and Attached_Image is not null) as Images
                                    ,(select Completion_Date from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=6 ) ACTIVITY_SENT_DATE
                                    ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=12 ) ACTIVITY_APPROVAL_STATUS
                                    ,(select Completion_Date from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=16 ) FOB_SENT_DATE
                                    ,(select DropdownValue from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS=13 ) FOB_APPROVAL_STATUS
                                    ,(select Completion_Date from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS= CASE WHEN Activity_Code IN (2, 3) THEN 5 ELSE 4 END ) SUBMISSION_TO_MERCHANT
									,(select Completion_Date from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS = 7 ) ACTIVITY_APPROVAL_DATE
                                    ,(select Completion_Date from ishman.dbo.Internal_CP_Dt where CP_Id =IM.CP_Id and Activity_Code = IM.Activity_Code and  CP_Type = IM.CP_Type and Color = IM.Color and Item_Code = IM.Item_Code AND PROCESS = CASE WHEN Activity_Code IN (1, 3) THEN 11 WHEN Activity_Code = 4 THEN 14 WHEN Activity_Code = 2 THEN 15 END ) FOB_APPROVAL_DATE
                                    
                                    from Order_St_Mt S 
                                    Join MERCH_ORDER_COLOR_DT M 
                                                On S.Style_No = M.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS
                                                and S.Order_No = M.Order_No  COLLATE SQL_Latin1_General_CP1_CI_AS
                                                and M.PATT_ADJ_QUANTITY > 0
                                    Join ISHMAN.DBO.Buyer_Mt V 
                                                on TRIM(S.Buyer_Code) = V.App_Buyer_Code  COLLATE SQL_Latin1_General_CP1_CI_AS
                                    Join Order_Mt O on S.Order_No = O.Order_No
                                    LEFT JOIN ISHMAN.dbo.Internal_CP_Mt IM  
                                                ON S.STYLE_NO=IM.Style_No  COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                AND S.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS 
                                                AND M.STYLE_NO=IM.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                                                AND M.ORDER_NO=IM.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS  
                                                AND IM.Item_Code=M.ITEM_CODE COLLATE SQL_Latin1_General_CP1_CI_AS 
                                    LEFT JOIN ISHMAN.DBO.FabricActivity F 
                                                ON F.Code_Id=IM.Activity_Code
                                    where 
                                        S.Shipped_Status = 'I' 
                                        and S.Buyer_Code = '{buyer_code}' COLLATE SQL_Latin1_General_CP1_CI_AS 
                                        AND ('{style_no}' = '' OR S.Style_No = '{style_no}') 
                                        AND ('{order_no}' = '' OR S.Order_No = '{order_no}')                        
                                    order by 
                                        CASE 
                                            WHEN IM.Order_No IS NOT NULL THEN 0 
                                            ELSE 1 
                                        END,
                                        S.Order_No """
            
            cursor.execute(sql_data)
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        if report_data:
            
            order_no_list = [row['ORDER_NO']  for row in report_data]
            where_clause = " OR ".join([f"',' + S.Order_No + ',' LIKE '%,{order},%'" for order in order_no_list])
            order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
        
            with connection.cursor() as cursor:
                
                # ---------------------------- [ final_img bind to order_no ] -------------------------
                sql_img = f"""
                    SELECT S.ORDER_NO, D.Final_Garment_Pic AS Garment_Img
                    FROM Sample_Inquiry_Mt S
                    JOIN Design_Dt D ON S.Dev_Code = D.Dev_Code
                    WHERE {where_clause}
                """
                cursor.execute(sql_img)
                img_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                cursor.close()
            
        order_activity_map = {}
        
        for row in report_data:
            order_no = row['ORDER_NO']
            if row.get('Activity_Code'):
                order_activity_map[order_no] = True

        last_Order_No = None
        loop_counter = 0

        for row in report_data:
            Order_No = row['ORDER_NO']

            if (Order_No != last_Order_No) and loop_counter != 0:
                row['border_codn'] = True

            last_Order_No = Order_No
            loop_counter += 1 

            if img_data:
                for val in img_data:
                    Img_Order_Str = val['ORDER_NO'].split(',')  # Handle multiple order numbers
                    if Order_No in Img_Order_Str:
                        row['Garment_Img'] = val['Garment_Img']
                        break

            row['has_activity'] = order_activity_map.get(Order_No, False)


        last_Order_No = None
        rowspan = 0
        last_row = None

        for row in report_data:
            Order_No = row['ORDER_NO']
            
            if Order_No == last_Order_No:
                rowspan += 1
            else:
                # If moving to a new ORDER_NO, assign rowspan to the first row of the previous group
                if last_row:
                    last_row['rowspan'] = rowspan
                
                # Reset for the new group
                rowspan = 1
                last_Order_No = Order_No
                last_row = row

        # Handle the final group
        if last_row:
            last_row['rowspan'] = rowspan
            
                    
        # ==================================== [ Ajax for Style and Order No ] ========================
        if call:= request.GET.get('call'):
            
            if call == 'get_style':
                
                buyer_code = request.GET.get('buyer_code')
                
                if buyer_code:
                    
                    with connections['ORACLE'].cursor() as cursor:
                    
                        sql_style = f""" select DISTINCT STYLE_NO FROM order_st_mt
                                            where SHIPPED_STATUS ='I' and Order_No Like '%ISH/F-38/%' 
                                            and TRIM(BUYER_CODE) = '{buyer_code}' order by STYLE_NO """
                        cursor.execute(sql_style)
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                context = {
                    'dropdown_styleNo': dropdown_styleNo
                }
                
                return JsonResponse(dropdown_styleNo,safe=False)
            
            elif call == 'get_order':
                
                buyer_code = request.GET.get('buyer_code')
                Style_No = request.GET.get('Style_No')
                
                if buyer_code and Style_No:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        sql_Order = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{buyer_code}' and STYLE_NO = '{Style_No}' """
                        cursor.execute(sql_Order)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                
                    return JsonResponse(dropdown_OrderNo, safe=False)
                
            elif call == 'get_comments':
                        
                Buyer = request.GET.get('Buyer')
                Style = request.GET.get('Style')
                Order = request.GET.get('Order')
                Item_Code = request.GET.get('Item_Code')
                CP_Type = request.GET.get('CP_Type')
                Activity_Code = request.GET.get('Activity_Code')
                
                if Buyer and Style and Order and Item_Code and CP_Type and Activity_Code:
                    
                    with connections['APPSDATA'].cursor() as cursor:
                        
                        sql_comments = """ select R.CP_Dt_Id, R.Remark, R.Entry_By, E.EmpName, FORMAT(R.Entry_On, 'dd-MMM-yy') as Entry_Date, 
                                            I.Field_Title, M.Buyer_Code, M.Style_No, M.Order_No, B.Buyer_Name 
                                                from 
                                                    ISHMAN.dbo.Internal_CP_Remark R
                                                join ISHMAN.dbo.Internal_CP_Mt M on R.CP_Id = M.CP_Id
                                                join ISHMAN.dbo.Internal_CP_Dt D on R.CP_Dt_Id = D.Id and R.CP_Id = D.CP_Id
                                                join ISHMAN.dbo.Buyer_Mt B on M.Buyer_Code = B.App_Buyer_Code
                                                join ISHMAN.dbo.EmployeeDetails E on R.Entry_By = E.EmpCode 
                                                join ISHMAN.dbo.Input_Generation I on D.Process = I.Field_id and D.Activity_Code = I.Description 
                                                    and I.Field_Type <> 'file'
                                                where 
                                                    M.Buyer_Code = %s and D.Style_No = %s and D.Order_No = %s
                                                    and D.Item_Code = %s and D.CP_Type = %s
                                                    and D.Activity_Code = %s """

                        cursor.execute(sql_comments,(Buyer,Style,Order,Item_Code,CP_Type,Activity_Code))
                        saved_cmts = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    return JsonResponse(saved_cmts,safe=False)
                
            elif call == 'get_excel':
                
                img_max_size = (90, 90)
                cell_height = 80
                cell_width = 30

                target = request.GET.get('type')
                
                try:
                    
                    img_index = []

                    if target == 'with_img':
                        
                        img_index = [3]
                        
                    # Match these headers with the actual <thead> in your frontend table
                    headers = [
                        'S No', 'BUYER NAME', 'CUT APPROVAL DATE', 'GARMENT IMAGE', 'STYLE NO',
                        'SELECTED STYLE NO', 'ORDER NO', 'ITEM CODE', 'FABRIC TYPE', 'CP TYPE', 'COLOR',
                        'ACTIVITY SEQ', 'ACTIVITY', 'SUBMISSION TO MERCHANT', 'ACTIVITY SENT TO BUYER', 'ACTIVITY APPROVAL', 'ACTIVITY APPROVAL DATE',
                        'FOB SENT TO BUYER', 'FOB APPROVAL', 'FOB APPROVAL DATE', 'MERCHANDISER'
                    ]
                    
                    seen_attachments = set()
                    datas = []

                    for idx, row in enumerate(report_data, start=1):
                        order_no = row.get('ORDER_NO')
                        garment_img = row.get('Garment_Img')
                        fabric_img = row.get('Images')

                        # Handle duplicate images based on ORDER NO
                        if order_no in seen_attachments:
                            garment_img = None
                            fabric_img = None
                        elif garment_img or fabric_img:
                            seen_attachments.add(order_no)

                        datas.append([
                            idx,  # S No
                            row.get('BUYER_NAME'),
                            row.get('Cut_Approval_Date'),
                            garment_img if target == 'with_img' else None,
                            row.get('STYLE_NO'),
                            row.get('Inq_style_No'),
                            order_no,
                            row.get('ITEM_CODE'),
                            row.get('FABRIC_TYPE'),
                            # fabric_img,
                            row.get('FORMATTED_CP_TYPE'),
                            row.get('COLOR'),
                            row.get('Activity_Seq'),
                            row.get('ACTIVITY_NAME'),
                            row.get('SUBMISSION_TO_MERCHANT'),
                            row.get('ACTIVITY_SENT_DATE'),
                            row.get('ACTIVITY_APPROVAL_STATUS'),
                            row.get('ACTIVITY_APPROVAL_DATE'),
                            row.get('FOB_SENT_DATE'),
                            row.get('FOB_APPROVAL_STATUS'),
                            row.get('FOB_APPROVAL_DATE'),
                            row.get('MERCHANDISER'),
                        ])

                    # Sort rows by ORDER NO (assumed in format like ORD/1234)
                    # datas.sort(key=lambda x: int(str(x[7]).split('/')[-1]) if x[7] else 0)
                    datas.sort(key=lambda x: int(str(x[6]).split('/')[-1]) if x[6] else 0)


                    # ✅ Only merge image columns for same ORDER NO
                    merge_columns = [3, 9]  # GARMENT IMAGE and Fabric Image
                    merge_instructions = {col: [] for col in merge_columns}

                    current_order = datas[0][6] if datas else None  # ORDER NO at index 6
                    merge_start = 2
                    row_index = 2

                    for row in datas:
                        order_no = row[6]
                        if order_no != current_order:
                            end_row = row_index - 1
                            if end_row > merge_start:
                                for col in merge_columns:
                                    merge_instructions[col].append((merge_start, end_row))
                            current_order = order_no
                            merge_start = row_index
                        row_index += 1

                    # ✅ Final group merge
                    end_row = row_index - 1
                    if end_row >= merge_start and end_row > merge_start:
                        for col in merge_columns:
                            merge_instructions[col].append((merge_start, end_row))


                    # Generate Excel file
                    excel_buffer = Export_Excel(
                        datas,
                        headers,
                        image_indixes=img_index,
                        max_size=img_max_size,
                        img_cell_width=cell_width,
                        img_cell_height=cell_height,
                        merge_cells=merge_instructions
                    )
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})    
            
            # elif call == 'get_excel':
                
            #     img_max_size = (90, 90)
            #     cell_height = 80
            #     cell_width = 30
                
            #     try:
                    
            #         headers = ['S No', 'Update Cut Approve', 'BUYER NAME', 'CUT APPROVAL DATE', 'GARMENT IMAGE', 'STYLE NO', 
            #                         'SELECTED STYLE NO', 'ORDER NO', 'ITEM CODE', 'FABRIC TYPE', 'Fabric Image', 'CP TYPE', 'COLOR', 
            #                             'ACTIVITY SEQ', 'ACTIVITY', 'SUBMISSION TO MERCHANT', 'ACTIVITY APPROVAL', 'ACTIVITY APPROVAL DATE',
            #                                 'FOB APPROVAL', 'FOB APPROVAL DATE', 'MERCHANDISER' ]
                
            #         img_index = [4, 10]
                    
            #         # ---------- [ Excel Data Formatting ] ------------------
            #         seen_attachments = set()
            #         datas = []
                    
            #         for row in report_data:
                        
            #             order_no = row['ORDER_NO']
            #             attach_file = row.get('attach_file') if row.get('attach_file') else ''

            #             # Check if this ORDER_NO already had an attachment
            #             if order_no in seen_attachments:
            #                 attach_file = None  # Skip attaching again
            #             elif attach_file:  # If there's an attachment and it's not yet recorded
            #                 seen_attachments.add(order_no)

            #             datas.append([
            #                 row['BUYER_NAME'],
            #                 attach_file,
            #                 row['STYLE_NO'],
            #                 order_no,
            #                 row['COUNTRY_NAME'],
            #                 row['ORDER_DATE'].strftime('%d-%b-%y'),
            #                 row['COLOR_COMBO'],
            #                 row['FABRIC_DESC'],
            #                 row['BUYER_ORDER_NO'],
            #                 row['EX_FACTORY'].strftime('%d-%b-%y') if row['EX_FACTORY'] else row['EX_FACTORY'],
            #                 row['QTY'],
            #                 # f"{row['QTY']:,}",
            #                 row.get('plan_unit_name'),
            #                 row.get('file_handover_date').strftime('%d-%b-%y') if row.get('file_handover_date') else row.get('file_handover_date'),
            #                 row.get('plan_delivery_date').strftime('%d-%b-%y') if row.get('plan_delivery_date') else row.get('plan_delivery_date') ,
            #                 row.get('plan_date').strftime('%d-%b-%y') if row.get('plan_date') else row.get('plan_date'),
            #                 row.get('plan_user_name'),
            #                 row.get('entry_on').strftime('%d-%b-%y') if isinstance(row.get('entry_on'), datetime) else row.get('entry_on'),
            #             ])
                    
            #         report_data = datas  # your input

            #         merge_columns = [0, 1, 2, 3, 5, 7]  # Column indexes to merge
            #         merge_instructions = {col: [] for col in merge_columns}

            #         # Sort based on ORDER_NO at index 3
            #         # report_data.sort(key=lambda x: x[3])
            #         report_data.sort(key=lambda x: int(x[3].split('/')[-1]))

            #         current_order = report_data[0][3] if report_data else None
            #         merge_start = 2
            #         row_index = 2

            #         for row in report_data:
            #             order_no = row[3]
            #             if order_no != current_order:
            #                 end_row = row_index - 1
            #                 if end_row > merge_start:
            #                     for col in merge_columns:
            #                         merge_instructions[col].append((merge_start, end_row))
            #                 current_order = order_no
            #                 merge_start = row_index
            #             row_index += 1

            #         # Final group
            #         end_row = row_index - 1
            #         if end_row >= merge_start:
            #             if end_row > merge_start:
            #                 for col in merge_columns:
            #                     merge_instructions[col].append((merge_start, end_row))
                            
    
            #         # # 👉 Assign the return value to excel_buffer
            #         excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height, merge_cells = merge_instructions)
            #         excel_buffer.seek(0)

            #         response = HttpResponse(
            #             excel_buffer.getvalue(),
            #             content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            #         )
            #         response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
            #         return response

            #     except Exception as e:
            #         return JsonResponse({"error": str(e)})

            else:
                return JsonResponse([],safe=False)
                
        search_indices = list(range(24))
        
        context = {
            'main_buttons': True,
            'base_rights': request.base_rights,
            'dropdown_buyer': dropdown_buyer,
            'search_indices': search_indices,
            'report_data': report_data,
            'today': date.today()
        }
        
        return render(request,'internal_cp_report.html',context)
    
    def post(self, request):
        
        count =  int(request.POST.get('count'))
        saved_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(count):
                
                style_no = request.POST.get(f'style_no_{i + 1}')
                order_no = request.POST.get(f'order_no_{i + 1}')
                approval_date = request.POST.get(f'cut_aprv_{i + 1}')
                
                if style_no and order_no and approval_date:
                    
                    update_date = """ Update Internal_CP_Mt set Cut_Approval_Date = %s where Style_No = %s and Order_No = %s """
                    cursor.execute(update_date, (approval_date, style_no, order_no))
                    
                    saved_flag = True
                    
            cursor.close()
            
            if saved_flag:
                messages.success(request, 'Dates are Updated Successfully')

        return redirect(request.get_full_path())