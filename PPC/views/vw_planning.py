from django.views import View
from django.shortcuts import render , redirect
from django.db import connections, connection
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from Database.models import *
from datetime import datetime ,date
from collections import Counter
from UserInterface.utils import Export_Excel
from django.core.cache import cache
import json
from django.db.models import F

class PlanningView(View):
    def get(self,request):
        
        buyer = request.GET.get("buyer")
        style_no = request.GET.get("style_no")
        order_no = request.GET.get('order_no')
        
        # Right of the buyer in KPI 
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer"
                                                        ,user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        # Comment Rights 
        comment = GlobalPermissions.objects.filter(deleted = False,menu_code = 'MU0043').values('perm_code__perm_name').first()
        
        if comment:
            perm = comment['perm_code__perm_name']
        else:
            perm = ''


        # =============================== [ ORACLE CONNECTION ] ============================
        with connections['ORACLE'].cursor() as cursor:
            
            sql_buyer = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' 
                                AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(sql_buyer) 
            dropdown_buyers = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # --------- [ Dropdown StyleNo ] ------------------
            if call := request.GET.get('call'):
                if call == 'get_style':
                    BuyerCode = request.GET.get('buyer')
                    
                    if BuyerCode:
                        style_sql = f""" select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I'
                                            and TRIM(BUYER_CODE) = '{buyer}' """
                        cursor.execute(style_sql)
                        dropdown_style = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_style,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                # --------- [ Dropdown OrderNo ] ------------------   
                elif call == 'get_order':
                    StyleNo = request.GET.get('style_no')
                    
                    if StyleNo:
                        order_sql = f""" select ORDER_NO FROM order_st_mt where SHIPPED_STATUS ='I' AND style_no = '{style_no}' """
                        cursor.execute(order_sql)
                        dropdown_order = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(dropdown_order,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
                    
                # ----------------- [ Item Code To show on clicking Fab Qlty ] -------------------
                elif call == 'get_Item':
                    RowStyle = request.GET.get('RowStyle')
                    RowOrder = request.GET.get('RowOrder')
                    
                    if RowStyle and RowOrder:
                        
                        item_sql = f"""  select DISTINCT A.STYLE_NO,A.ORDER_NO,A.process_item as ITEM_CODE
                                            ,A.order_color as COLOR_COMBO,A.patt_avg as AVERAGE
                                            from MERCH_ORDER_COLOR_SIZE_AVG_DT A 
                                            JOIN  ORDER_ST_MT S ON A.STYLE_NO=S.STYLE_NO AND A.ORDER_NO=S.ORDER_NO
                                            where A.order_no ='{RowOrder}' and a.style_no='{RowStyle}'
                                            ORDER BY A.STYLE_NO """
                        cursor.execute(item_sql)
                        ItemCode = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(ItemCode,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                 
                # ----------------------------- [ Saved Comments ] --------------------------
                elif call == 'get_comments':
                    AllocateID = request.GET.get('allocate_id')
                    if AllocateID and AllocateID != 'undefined' :
                        comments = list(ppc_allocate_comment.objects.filter(allocate_id = AllocateID).values('comment','entry_by__empname','entry_on'))
                        return JsonResponse(comments,safe=False)
                    else:
                        return JsonResponse([],safe=False)            

                # ---------------------------- [ Report Records ] ------------------
                elif call == 'get_records':
                    
                    buyer = request.GET.get('SelectedBuyer')
                    style_no = request.GET.get('SelectedStyle')
                    order_no = request.GET.get('SelectedOrder')
                    
                    filter_conditions = ''
                    
                    if buyer and style_no and order_no:
                        filter_conditions = f"and o.style_no='{style_no}' AND o.ORDER_NO='{order_no}' AND TRIM(s.Buyer_code) ='{buyer}'"
                    elif buyer and style_no:
                        filter_conditions = f"and o.style_no='{style_no}' AND TRIM(s.Buyer_code) ='{buyer}'"
                    elif buyer and order_no:
                        filter_conditions = f"and o.ORDER_NO='{order_no}' AND TRIM(s.Buyer_code) ='{buyer}'"
                    else:
                        filter_conditions = f"and TRIM(s.Buyer_code) ='{buyer}'"
                        
                        # ,(select WM_CONCAT(DISTINCT item_SUBGROUP || ' '  || COUNT || ' '  || FABRIC_CONSTRUCTION || ' '  || WIDTH) 
                        #   from item_mt  where item_code in(select item_code from MERCH_ORDER_COLOR_DT 
                        #   where style_no=s.style_no and order_no=s.order_no) ) as fabric_Qlty
                        
                    report_sql = f""" select ROW_NUMBER() OVER (PARTITION BY S.STYLE_NO, S.ORDER_NO ORDER BY O.COLOR_COMBO, O.PO_BO_NO) AS ROWNUMBER,
                                        B.BUYER_NAME,S.BUYER_CODE,s.style_no,s.order_no,o.country_code,c.Country_Name, order_date,
                                        o.color_combo,o.po_bo_no BUYER_ORDER_NO,o.ship_date as EX_FACTORY,sum(nvl(o.quantity,0)) qty ,S.ORDER_DATE AS ENTRY_DATE
                                        ,(select WM_CONCAT(DISTINCT item_subgroup) from item_mt  where item_code in(select item_code from MERCH_ORDER_COLOR_DT where style_no=s.style_no and order_no=s.order_no) ) as fabric_desc
                                        from  
                                        order_st_mt s
                                        join order_dt o  on  s.style_no=o.style_no and s.order_no=o.order_no 
                                        JOIN BUYER_MT B ON S.BUYER_CODE=B.BUYER_CODE
                                        JOIN COUNTRY_MT C on o.country_code = C.country_code
                                        where S.SHIPPED_STATUS ='I' and
                                        order_date >= '2024-07-01'
                                        {filter_conditions}
                                        group by s.style_no,s.order_no,s.buyer_code,o.country_code,o.color_combo,o.po_bo_no 
                                        ,o.ship_date,B.BUYER_NAME ,S.ORDER_DATE, c.Country_Name
                                        order by TO_NUMBER(REGEXP_SUBSTR(S.ORDER_NO, '[0-9]+$', 1, 1)),S.ORDER_NO,ROWNUMBER """
                    
                    cursor.execute(report_sql)
                    report_data  = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]

                    cursor.close()
                    
                    order_no_list = list({row['ORDER_NO'] for row in report_data})  # Using a set comprehension for uniqueness
                    order_no_str = ", ".join(f"'{no}'" for no in order_no_list)
                    
                    
                    order_no_counts = Counter(item['ORDER_NO'] for item in report_data) # Count occurrences of ORDER_NO [ Do Not Touch This ]
                    
                    
                    with connection.cursor() as cursor:
                        
                        for row in report_data:
                            # ----------- [ adding order no count ] ------------
                            row['ORDER_NO_COUNT'] = order_no_counts[row['ORDER_NO']]
                            
                            # --------------- [ Adding the Existing/Saved report_data ] -------------------
                            
                            sql = """ select p.*,E.EmpName as plan_user_name, U.unit_name as plan_unit_name  from ppc_allocate p 
                                        join EmployeeDetails E on P.plan_user = E.EmpCode
                                        left join Unit U on p.planning_unit = U.Unit_Code
                                        where buyer_name = %s AND style_no = %s AND order_no = %s 
                                        AND color_combo = %s AND buyer_order_no = %s """
                            cursor.execute(sql,(row['BUYER_CODE'], row['STYLE_NO'], row['ORDER_NO'], row['COLOR_COMBO'], row['BUYER_ORDER_NO']))
                            existing_record = [{cursor.description[i][0].lower(): value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            # existing_record = list(ppc_allocate.objects.filter(buyer_name = row['BUYER_CODE'], 
                            #                                                 style_no = row['STYLE_NO'], 
                            #                                                 order_no = row['ORDER_NO'],
                            #                                                 color_combo = row['COLOR_COMBO'],
                            #                                                 buyer_order_no = row['BUYER_ORDER_NO']).values())
                            
                            for item in existing_record:
                                if (
                                        item['buyer_name'] == row['BUYER_CODE'] 
                                        and item['style_no'] == row['STYLE_NO'] 
                                        and item['order_no'] == row['ORDER_NO'] 
                                        and item['color_combo'] == row['COLOR_COMBO'] 
                                        and item['buyer_order_no'] == row['BUYER_ORDER_NO']
                                    ):
                                    
                                    row.update(item)
                                        
                        # ----------------------- [ To Fetch The Saved Img For the Required Order No ] ------------------       

                            if report_data:
                                sql_1 = f""" SELECT mt.Dev_Code, mt.Order_No, dt.Final_Garment_Pic FROM Sample_Inquiry_Mt mt 
                                                join Design_Dt dt on mt.Dev_Code = dt.Dev_Code

                                                WHERE EXISTS (
                                                    SELECT 1
                                                    FROM STRING_SPLIT(mt.ORDER_NO, ',') AS val
                                                    WHERE val.value IN ({order_no_str})
                                                )  """
                                cursor.execute(sql_1)
                                img_saved = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                                
                        cursor.close()
                        
                    # ------------ [ Adding the Final Garment If Saved ] --------------
                    for row in report_data:
                        for img in img_saved:
                            order_no_list = str(img['Order_No']).split(',')
                            
                            for item in order_no_list:
                                if row['ORDER_NO'] == item.strip():  # strip to remove whitespace
        
                                    row['attach_file'] = img['Final_Garment_Pic']
                
                    context = {
                        'report_data': report_data,
                    }
                    
                    # cache.set('report_data', report_data, timeout=600)  # 10 mins
                    cache.set('report_data', report_data, timeout=6000)  # 10 mins
                    
                    return JsonResponse(report_data,safe=False)
                
                elif call == 'get_excel':
                    target = request.GET.get('type')
                    print('called')
                    if target == 'Management':
                        print('if')
                        
                        img_max_size = (200, 200)
                        cell_height = 200
                        cell_width = 70
                    elif target == 'Yourself':
                        print('elif')
                        
                        img_max_size = (90, 90)
                        cell_height = 80
                        cell_width = 30
                        
                    try:
                        
                        headers = [ 'Buyer Name', 'Attach Image', 'Style No', 'Order No', 'Country Code', 'Order Date', 'Color Combo', 'Fab Qlty', 'Buyer Order No', 
                                        'Actual Delv Date', 'Qty', 'Planning Unit', 'File Handover Date (Start Date)', 'Plan Factory Del Date (End Date)', 'PCD Date', 'Plan Date', 
                                            'Plan User', 'Entry Date']
                    
                        img_index = [1]  # Adjust indexes to match your image columns
                        
                        report_data = cache.get('report_data', [])
                        
                        # ---------- [ Excel Data Formatting ] ------------------
                        seen_attachments = set()
                        datas = []
                        print('kfjaklfjakfka', datas)
                        print('kfjaklfjakfka', report_data)
                        for row in report_data:
                            
                            order_no = row['ORDER_NO']
                            attach_file = row.get('attach_file') if row.get('attach_file') else ''

                            # Check if this ORDER_NO already had an attachment
                            if order_no in seen_attachments:
                                attach_file = None  # Skip attaching again
                            elif attach_file:  # If there's an attachment and it's not yet recorded
                                seen_attachments.add(order_no)

                            datas.append([
                                row['BUYER_NAME'],
                                attach_file,
                                row['STYLE_NO'],
                                order_no,
                                row['COUNTRY_NAME'],
                                row['ORDER_DATE'].strftime('%d-%b-%y'),
                                row['COLOR_COMBO'],
                                row['FABRIC_DESC'],
                                row['BUYER_ORDER_NO'],
                                row['EX_FACTORY'].strftime('%d-%b-%y') if row['EX_FACTORY'] else row['EX_FACTORY'],
                                row['QTY'],
                                # f"{row['QTY']:,}",
                                row.get('plan_unit_name'),
                                row.get('file_handover_date').strftime('%d-%b-%y') if row.get('file_handover_date') else row.get('file_handover_date'),
                                row.get('plan_delivery_date').strftime('%d-%b-%y') if row.get('plan_delivery_date') else row.get('plan_delivery_date') ,
                                row.get('pcd_date').strftime('%d-%b-%y') if row.get('pcd_date') else row.get('pcd_date'),
                                row.get('plan_date').strftime('%d-%b-%y') if row.get('plan_date') else row.get('plan_date'),
                                row.get('plan_user_name'),
                                row.get('entry_on').strftime('%d-%b-%y') if isinstance(row.get('entry_on'), datetime) else row.get('entry_on'),
                            ])
                        
                        # order_no_count = report_data[0]['ORDER_NO_COUNT']  # Assuming all rows have the same count

                        # start_row = 2  # Assuming header is row 1
                        # end_row = start_row + order_no_count - 1

                        # merge_instructions = {
                        #     0: [(start_row, end_row)],
                        #     1: [(start_row, end_row)],
                        #     2: [(start_row, end_row)],
                        #     3: [(start_row, end_row)],
                        #     5: [(start_row, end_row)],
                        #     7: [(start_row, end_row)],
                        # }
                        
                        # ---------------- [ Data For the Column Merge in the Excel Exported ] -------------------
                        # merge_columns = [0, 1, 2, 3, 5, 7]  # Column indexes to merge
                        # merge_instructions = {col: [] for col in merge_columns}

                        # report_data.sort(key=lambda x: x['ORDER_NO'])  # Ensure it's sorted
                        # current_order = None
                        # start_row = 2  # Excel rows start after headers
                        # row_index = 2

                        # for i, row in enumerate(report_data):
                        #     order_no = row['ORDER_NO']
                        #     if order_no != current_order:
                        #         if i > 0:
                        #             end_row = row_index - 1
                        #             if end_row > merge_start:
                        #                 for col in merge_columns:
                        #                     merge_instructions[col].append((merge_start, end_row))
                        #         current_order = order_no
                        #         merge_start = row_index
                        #     row_index += 1

                        # # Handle last group
                        # end_row = row_index - 1
                        # if end_row > merge_start:
                        #     for col in merge_columns:
                        #         merge_instructions[col].append((merge_start, end_row))
                        
                        
                        report_data = datas  # your input

                        merge_columns = [0, 1, 2, 3, 5, 7]  # Column indexes to merge
                        merge_instructions = {col: [] for col in merge_columns}

                        # Sort based on ORDER_NO at index 3
                        # report_data.sort(key=lambda x: x[3])
                        report_data.sort(key=lambda x: int(x[3].split('/')[-1]))

                        current_order = report_data[0][3] if report_data else None
                        merge_start = 2
                        row_index = 2

                        for row in report_data:
                            order_no = row[3]
                            if order_no != current_order:
                                end_row = row_index - 1
                                if end_row > merge_start:
                                    for col in merge_columns:
                                        merge_instructions[col].append((merge_start, end_row))
                                current_order = order_no
                                merge_start = row_index
                            row_index += 1

                        # Final group
                        end_row = row_index - 1
                        if end_row >= merge_start:
                            if end_row > merge_start:
                                for col in merge_columns:
                                    merge_instructions[col].append((merge_start, end_row))
                                
        
                        # # 👉 Assign the return value to excel_buffer
                        excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height, merge_cells = merge_instructions)
                        excel_buffer.seek(0)

                        response = HttpResponse(
                            excel_buffer.getvalue(),
                            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                        )
                        response['Content-Disposition'] = 'attachment; filename="inquiry_report.xlsx"'
                        return response

                    except Exception as e:
                        return JsonResponse({"error": str(e)})
                
            
        # ============================ [ Default Data ] ==============================================
        
        # unit_data = Unit.objects.values('unit_code','unit_name').order_by('unit_name')
        unit_data = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
                            user_id = request.session.get('userid')).values("unit_code",
                            unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
                    
        # Serialize the data to JSON
        unit_data_json = json.dumps(list(unit_data))
        display_data = ppc_allocate.objects.filter(order_no=order_no,style_no=style_no)
            
        context = {
            "main_buttons":False,
            'unit_data': unit_data_json,
            "dropdown_buyers":dropdown_buyers,
            'perm': perm,
            'base_rights' : request.base_rights, 
            'display_data':display_data,
        }
        return render(request,"planning.html",context)
    
    def post(self,request):
        
        numbers = request.POST.get('numbers')
        counter = int(numbers)
        
        saved_flag = False
        update_flag = False
        comment_flag = False
        
        for i in range(counter):
            
            buyer_name = request.POST.get(f'buyer_code_{i}')
            style_no = request.POST.get(f'style_no_{i}')
            order_no = request.POST.get(f'order_no_{i}')
            country_code = request.POST.get(f'country_code_{i}')
            order_date = request.POST.get(f'order_date_{i}')
            color_combo = request.POST.get(f'color_combo_{i}')
            buyer_order_no = request.POST.get(f'buyer_order_no_{i}')
            ex_factory = request.POST.get(f'ex_factory_{i}')
            quantity = request.POST.get(f'qty_{i}')
            entry_date = request.POST.get(f'entry_date_{i}')
            handover_date = request.POST.get(f'handover_date_{i}') or None
            planning_unit = request.POST.get(f'planning_unit_{i}') 
            pcd_date = request.POST.get(f'pcd_date_{i}') or None
            plan_date = request.POST.get(f'plan_date_{i}') or None
            plan_user = request.POST.get(f'plan_user_{i}')
            delv_date = request.POST.get(f'delv_date_{i}') or None
            attach_file = request.FILES.get(f'img_attach_{i}')
            
            if not attach_file:
                saved_attach_file = request.POST.get(f'img_saved_{i}')
                attach_file = saved_attach_file
                
            entry_on = datetime.now()
                
            if planning_unit or handover_date or delv_date:
                
                try:
                    planning_unit_obj = Unit.objects.get(unit_code=planning_unit) if planning_unit else None
                except Unit.DoesNotExist:
                    planning_unit_obj = None  # Set to None if the unit does not exist
        
                data = {
                    "buyer_name":buyer_name,
                    "style_no":style_no,
                    "order_no":order_no,
                    "country_code":country_code,
                    "order_date":order_date,
                    "color_combo":color_combo,
                    "buyer_order_no":buyer_order_no,
                    "ex_factory":ex_factory,
                    "quantity":quantity,
                    "entry_date":entry_date,
                    "file_handover_date": handover_date,
                    "planning_unit": planning_unit_obj,
                    'pcd_date' : pcd_date,
                    "plan_date": plan_date,
                    "plan_user":Employee.objects.get(empcode=request.session['userid']),
                    "plan_delivery_date": delv_date,
                    'attach_file':attach_file,
                }

                is_data = ppc_allocate.objects.filter(buyer_name = buyer_name, style_no = style_no, order_no = order_no, color_combo = color_combo, 
                                                      buyer_order_no = buyer_order_no)

                if not is_data.exists():

                    last_code = ppc_allocate.objects.values('allocate_id').last()
                    allocate_id = int(last_code['allocate_id'])+1 if last_code else 1
                    
                    ppc_allocate.objects.create(**data,allocate_id = allocate_id,entry_on = entry_on,entry_by = Employee.objects.get(empcode = request.session.get('userid')))
                    ppc_allocate_log.objects.create(**data, allocate_id = ppc_allocate.objects.get(allocate_id = allocate_id), entry_on = entry_on, entry_by = Employee.objects.get(empcode = request.session.get('userid')))
                    saved_flag = True
                    # messages.success(request,"Data has been saved Successfully")
                    
                else:

                    last_code = ppc_allocate.objects.filter(buyer_name = buyer_name, style_no = style_no, order_no = order_no, color_combo = color_combo, buyer_order_no = buyer_order_no).values('allocate_id').last()
                    allocate_id = int(last_code['allocate_id']) if last_code else None
                    
                    existing_data = is_data.first()
                    
                    # new_plan_date = (datetime.strptime(data['plan_date'], "%Y-%m-%d")) if data['plan_date'] else None
                    new_plan_delivery_date = (datetime.strptime(data['plan_delivery_date'], "%Y-%m-%d")).date() if data['plan_delivery_date'] else None 
                    new_file_handover_date = (datetime.strptime(data['file_handover_date'], "%Y-%m-%d")).date() if data['file_handover_date'] else None
                    new_pcd_date = (datetime.strptime(data['pcd_date'], "%Y-%m-%d")).date() if data['pcd_date'] else None
                    new_attach_file = data['attach_file'] or None
                    # new_unit_code = data['planning_unit'].unit_code or None
                    new_unit_code = data['planning_unit'].unit_code if data['planning_unit'] else None
                    saved_unit = existing_data.planning_unit.unit_code if existing_data.planning_unit else None
                    
                    is_update = False
                    if new_unit_code:
                        if (saved_unit != new_unit_code):
                            is_update = True
                            
                    if new_plan_delivery_date:
                        if (existing_data.plan_delivery_date != new_plan_delivery_date):
                            is_update = True
                            
                    if new_file_handover_date:
                        if (existing_data.file_handover_date != new_file_handover_date):
                            is_update = True
                            
                    if new_pcd_date:
                        if (existing_data.pcd_date != new_pcd_date):
                            is_update = True
                    if new_attach_file:
                        if (existing_data.attach_file != attach_file):
                            is_update = True
                    # if new_plan_date:
                    #     if (existing_data.plan_date != new_plan_date):
                    #         is_update = True 
                            
                    if is_update :
                        for field, value in data.items():
                            setattr(existing_data, field, value)
                            
                        if attach_file:
                            existing_data.attach_file = attach_file  # Will save to upload_to directory
                            
                        existing_data.planning_unit = Unit.objects.get(unit_code=planning_unit)
                        existing_data.file_handover_date = handover_date
                        existing_data.plan_delivery_date = delv_date
                        existing_data.pcd_date = pcd_date
                        existing_data.plan_date = plan_date
                        existing_data.plan_user = Employee.objects.get(empcode=request.session['userid'])
                        existing_data.entry_by = Employee.objects.get(empcode=request.session['userid'])
                        existing_data.entry_on = entry_on
                        existing_data.save()
                                             
                        # is_data.update(**data)
                        ppc_allocate_log.objects.create(**data,allocate_id = ppc_allocate.objects.get(allocate_id = allocate_id),entry_on = entry_on,entry_by = Employee.objects.get(empcode = request.session.get('userid')))
                        update_flag = True
                        # messages.warning(request,'Updated Successfully')
                                            
                    else:
                        print('else')
                                         
                merc_cmt = request.POST.get(f'merc_cmt_{i}')
                ppc_cmt = request.POST.get(f'ppc_cmt_{i}')
                                
                if merc_cmt:
                    comm_person = 'M'
                    comment = merc_cmt
                if ppc_cmt:
                    comm_person = 'P'
                    comment = ppc_cmt
                    
                if merc_cmt or ppc_cmt:
                    
                    data = {
                        'comment': comment,
                        'comm_person': comm_person,
                    }
                    # is_cmt = ppc_allocate_comment.objects.filter(allocate_id = allocate_id)
                    # if is_cmt.exists():
                    #     is_cmt.update(**data)
                    # else:
                    ppc_allocate_comment.objects.create(**data,entry_on = entry_on,allocate_id = ppc_allocate.objects.get(allocate_id = allocate_id),entry_by = Employee.objects.get(empcode = request.session.get('userid')))
                    comment_flag = True
        
        if saved_flag and update_flag:
            messages.success(request,"Data has been saved & Updated Successfully")
        elif saved_flag:
            messages.success(request,'Data has been saved Successfully')
        elif update_flag:
            messages.warning(request,'Updated Successfully')
        elif comment_flag:
            messages.success(request,'Comments has been saved Successfully')
            
            
        return redirect("PlanningPage")