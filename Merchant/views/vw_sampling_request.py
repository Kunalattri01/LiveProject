from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from datetime import datetime, date, timedelta
from django.db import connection, connections
from django.http import JsonResponse
from django.contrib import messages

class SamplingRequestView(View):
    def get(self, request):
        
        current_date = date.today()
        prev_date = date.today() - timedelta(60)
        
        Req_No = request.GET.get('Req_No')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        head_merchant = Employee.objects.filter(active=True,dgm=True).values('empname','empcode').order_by('empname')
        
        buyer_code_list = tuple(row['apps_buyer_code'] for row in dropdown_buyer)
        buyer_code_str = ', '.join(f"'{b}'" for b in buyer_code_list)
        
        with connection.cursor() as cursor:
            
            # --------------- UOM Dropdown ----------------------------
            sql_UOM = """ Select Id, UOM from UOM where Active = 1 order by UOM """
            cursor.execute(sql_UOM)
            dropdown_UOM = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            sql_req = f""" Select Req_No from Sample_Request_Mt where Buyer_Code In ({buyer_code_str})  """
            cursor.execute(sql_req)
            dropdown_req = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # -------------------------------- [ For Print ] ---------------------------
            sql_saved = """ Select Mt.Req_No, Mt.Req_Date, b.Buyer_Name AS Buyer_Code,  Mt.Delv_Date, E.EmpName AS Merchant_Code, Mt.Req_Type, Mt.Process, V.VENDOR_NAME as Vendor_Code,
                                Dt.Item_Group, Dt.Item_SubGroup, Dt.Greige_Item, U.UOM as Uom_Id, Dt.Final_Item, Dt.Qty, Dt.Process_Exists, Dt.Greige_Exists, Dt.Remarks,Dt.Shrinkage from Sample_Request_Mt Mt
                                join Sample_Request_Dt Dt On Mt.Req_No = Dt.Req_No
								JOIN Buyer_Mt B ON MT.Buyer_Code = B.App_Buyer_Code
								JOIN EmployeeDetails E ON MT.Merchant_Code = e.EmpCode
								JOIN appsdata.dbo.APVENDOR_MT V on Mt.Vendor_Code COLLATE SQL_Latin1_General_CP1_CI_AS = V.VENDOR_CODE
								join UOM U on Dt.Uom_Id = U.Id
                                where Mt.Req_No = %s """
                                
            cursor.execute(sql_saved, (Req_No, ))
            saved_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            

            print_data = []
            for row in saved_data:
                is_exists = False
                for val in print_data:
                    if row['Req_No'] == val['Req_No']:
                        val['Final_Dtls'].append({
                            'Final_Item' : row['Final_Item'],
                            'Uom_Id' : row['Uom_Id'],
                            'Qty' : row['Qty'],
                            'Remarks' : row['Remarks'],
                            'Process_Exists' : row['Process_Exists'],
                            'Shrinkage' : row['Shrinkage'],
                        })
                        is_exists = True
                        
                if not is_exists:
                    print_data.append({
                        'Req_No' : row['Req_No'],
                        'Req_Date' : row['Req_Date'],
                        'Buyer_Code' : row['Buyer_Code'],
                        'Merchant_Code' : row['Merchant_Code'],
                        'Req_Type' : row['Req_Type'],
                        'Process' : row['Process'],
                        'Vendor_Code' : row['Vendor_Code'],
                        'PO_NO' : 'N/A',
                        'Greige_Dtls' : [{
                            'Greige_Item': row['Greige_Item'],
                            'Uom_Id': row['Uom_Id'],
                            'Greige_Exists': row['Greige_Exists'],
                        }],
                        'Final_Dtls': [{
                            'Final_Item' : row['Final_Item'],
                            'Uom_Id' : row['Uom_Id'],
                            'Qty' : row['Qty'],
                            'Remarks' : row['Remarks'],
                            'Process_Exists' : row['Process_Exists'],
                            'Shrinkage' : row['Shrinkage'],
                        }]
                    })
                    
            cursor.close()
            
        
        with connections['ORACLE'].cursor() as cursor:
            # ------------------------------ Process Dropdown -----------------------
            sql_process = """ Select PROCESS From Process_Mt where Department In ('PURCHASE','SOURCING') AND IS_ACTIVE = 'Y' 
                                    AND PROCESS NOT IN('SINGING','LACE CUT','EBM.CUT WORK','DORI MAKING','RE-WORK','CHINTING')
                                    ORDER BY PROCESS  """
            cursor.execute(sql_process)
            process_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------------------ Vendor Dropdown -------------------------
            sql_vendor = """ select VENDOR_CODE, VENDOR_NAME from APVENDOR_MT where VEN_ACTIVE = 'Y' order by VENDOR_NAME """
            cursor.execute(sql_vendor)
            vendor_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

            # =============================== ItemGrp Dropdown in table ====================================
            sql_itemgrp = """ Select Item_Group from ItemGroup_Mt Where Active = 'A' order by Item_Group """
            cursor.execute(sql_itemgrp)
            dropdown_itemgrp = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # ------------------------------ PO Dropdown -------------------------
            sql_po = f""" SELECT M.PO_NO, M.PO_DATE, V.VENDOR_NAME, D.ITEM_CODE, D.QUANTITY, D.PRICE, M.PROCESS, I.ITEM_GROUP, I.ITEM_SUBGROUP 
                            FROM PO_MT M 
                                JOIN PO_DT D ON M.PO_NO = D.PO_NO
                                JOIN ITEM_MT I ON D.ITEM_CODE = I.ITEM_CODE
                                JOIN APVENDOR_MT V ON M.VENDOR_CODE = V.VENDOR_CODE
                            WHERE M.PO_TYPE IN('P','G') AND PO_STOP = 'N' AND M.PO_DATE BETWEEN TO_DATE('{prev_date}', 'YYYY-MM-DD') AND TO_DATE('{current_date}', 'YYYY-MM-DD') AND BULK_PO_TYPE IN('B','S') """
                            
            cursor.execute(sql_po)
            po_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        if call := request.GET.get('call'):
            
            if call == 'get_table':
                
                process = request.GET.get('process')
                req_type = request.GET.get('req_type')
                po_no = request.GET.get('po_no')
                
                with connections['ORACLE'].cursor() as cursor:
                    
                    # ----------------------------- Selected POs Detail ----------------------------
                    sql_selected_po = """ SELECT M.PO_NO, M.PO_DATE, V.VENDOR_NAME, D.ITEM_CODE, D.QUANTITY, D.PRICE, M.PROCESS, 
                                                I.ITEM_GROUP, I.ITEM_SUBGROUP 
                                                FROM PO_MT M 
                                                    JOIN PO_DT D ON M.PO_NO = D.PO_NO
                                                    JOIN ITEM_MT I ON D.ITEM_CODE = I.ITEM_CODE
                                                    JOIN APVENDOR_MT V ON M.VENDOR_CODE = V.VENDOR_CODE
                                                WHERE M.PO_NO = %s """
                                                
                    cursor.execute(sql_selected_po, (po_no, ))
                    selected_po = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
            
                context = {
                    'req_type' : req_type,
                    'process' : process,
                    'selected_po': selected_po,
                    'dropdown_itemgrp': dropdown_itemgrp,
                }
                
                return JsonResponse(context , safe= False)
            
            elif call == 'Item_SubGroup':
                
                    item_grp = request.GET.get('item_grp')
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        oracle_1 = """ select Item_SubGroup from ItemSubGroup_Mt where Active = 'A' and Item_Group = %s order by Item_SubGroup """
                        cursor.execute(oracle_1,(item_grp,))
                        itemSubGrp_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    context = { 'Item_SubGroup': itemSubGrp_dropdown }
                    return JsonResponse(context, safe=False)
                
            elif call == 'ItemCode':
                
                item_grp = request.GET.get('item_grp')
                item_sub_group = request.GET.get('item_sub_group')

                if item_grp and item_sub_group:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        oracle_2 = """ select Item_Code from Item_Mt where Item_Group = %s and Item_SubGroup = %s and Active = 'A' order by Item_Code """
                        cursor.execute(oracle_2,(item_grp, item_sub_group))
                        itemCode_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                        cursor.close()
                        
                    with connection.cursor() as cursor:
                                    
                        sql_itemgrp_ishman = """ Select Greige_Item, Final_Item from Sample_Request_Dt where Item_Group = %s and Item_SubGroup = %s """
                        cursor.execute(sql_itemgrp_ishman,(item_grp, item_sub_group))
                        ishman_itemgrp = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]

                        cursor.close()
                        
                    existing_codes = set(item['ITEM_CODE'] for item in itemCode_dropdown)

                    if ishman_itemgrp:
                        
                        for ishman_row in ishman_itemgrp:
                            greige_item = ishman_row.get('Greige_Item')
                            final_item = ishman_row.get('Final_Item')

                            if greige_item and greige_item not in existing_codes:
                                itemCode_dropdown.append({'ITEM_CODE': greige_item})
                                existing_codes.add(greige_item)

                            if final_item and final_item not in existing_codes:
                                itemCode_dropdown.append({'ITEM_CODE': final_item})
                                existing_codes.add(final_item)
                                
                    context = { 'Item_Code': itemCode_dropdown }
                    return JsonResponse(context,safe=False)
                
            elif call == 'Stock_dtls':
                
                item_code = request.GET.get('item_code')
                
                with connections['ORACLE'].cursor() as cursor:
                    
                    sql_stock = f""" SELECT M.ITEM_GROUP, M.ITEM_SUBGROUP, I.ITEM_CODE, I.STOCK_OK, I.LOCATION,
                                        DECODE(M.IS_RAW, 
                                                'G', 'GRIGE ITEM', 
                                                'P', 'PROCESS ITEM', 
                                                'UNKNOWN') AS ITEM_TYPE
                                        FROM 
                                            ITEM_LOCATION_MT I
                                            JOIN ITEM_MT M ON I.ITEM_CODE=M.ITEM_CODE AND M.ACTIVE='A' AND ITEM_GROUP='FABRIC' 
                                        WHERE 
                                            I.ITEM_CODE = '{item_code}' 
                                        AND 
                                        I.LOCATION IS NOT NULL
                                        ORDER BY M.ITEM_SUBGROUP,I.LOCATION  """  
                    
                    cursor.execute(sql_stock)
                    stock_data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                
                context = { 'stock_data': stock_data }
                return JsonResponse(context,safe=False)
                     
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'dropdown_buyer': dropdown_buyer,
            'head_merchant': head_merchant,
            'current_date': current_date,
            'process_data': process_data,
            'vendor_data': vendor_data,
            'dropdown_UOM': dropdown_UOM,
            'po_data': po_data,
            'dropdown_req': dropdown_req,
            'saved_data': print_data
        }
        
        return render(request, 'sampling_request.html', context)
    
    def post(self, request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        row_count = request.POST.get('row_count')
        
        req_no = request.POST.get('req_no')
        code_id = request.POST.get('code_id')
        req_date = request.POST.get('request_date')
        buyer_code = request.POST.get('buyer_code')
        merchant_code = request.POST.get('merchant_code')
        req_type = request.POST.get('req_type')
        process = request.POST.get('process')
        vendor_code = request.POST.get('vendor_code')
        delv_date = request.POST.get('delv_date')
        po_no = request.POST.get('po_no')
        
        saved_flag = False
        update_flag = False
        
        print('row_count : ',row_count)
        print('req_date : ',req_date)
        print('buyer_code : ',buyer_code)
        print('merchant_code : ',merchant_code)
        print('req_type : ',req_type)
        print('process : ',process)
        print('vendor_code : ',vendor_code)
        print('delv_date : ',delv_date)
        
        print('entry_on : ',entry_on)
        print('entry_by : ',entry_by)
        
        
        
        with connection.cursor() as cursor:
            
            if not req_no:
                
                fetch_id = """ Select ISNULL(MAX(CODE_ID + 1), 1) AS NEXT_ID from Sample_Request_Mt """
                cursor.execute(fetch_id)
                next_code = cursor.fetchone()
                
                if next_code:
                    code_id = next_code[0]
                    req_no = f'SRF/F-38/{code_id}'
                    
                    print('code_id', code_id)
                    print('req_no', req_no)
                
                insert_mt = """ insert into Sample_Request_Mt( Req_No, Code_Id, Req_Date, Buyer_Code, Merchant_Code, Req_Type, Process, Vendor_Code, Delv_Date, PO_NO, Entry_By, Entry_On )
                        values ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s ) """
                
                cursor.execute(insert_mt, (req_no, code_id, req_date, buyer_code, merchant_code, req_type, process, vendor_code, delv_date, po_no, entry_by, entry_on))
                saved_flag = True
        
            if process == 'READY FABRIC':
                
                for i in range(int(row_count) + 1):
                    
                    item_group = request.POST.get(f'item_group_{i}')
                    sub_grp = request.POST.get(f'sub_grp_{i}')
                    item_code = request.POST.get(f'item_code_{i}')
                    uom = request.POST.get(f'uom_{i}')
                    qty = request.POST.get(f'qty_{i}')
                    shrinkage = request.POST.get(f'shrinkage_{i}')

                    # content = request.POST.get(f'content_{i}')
                    # count = request.POST.get(f'count_{i}')
                    # construction = request.POST.get(f'construction_{i}')
                    # width = request.POST.get(f'width_{i}')
                    # color = request.POST.get(f'color_{i}')
                    # gsm = request.POST.get(f'gsm_{i}')
                    
                    remark = request.POST.get(f'remark_{i}')
                    
                    insert_dt = """ Insert into Sample_Request_Dt( Req_No, Item_Group, Item_SubGroup, Greige_Item, Uom_Id, Final_Item, Qty, Shrinkage,
                                         Remarks )  
                                        values(%s, %s, %s, %s, %s, %s, %s, %s, %s) """
                        
                    cursor.execute(insert_dt, (req_no, item_group, sub_grp, '', uom, item_code, qty, shrinkage, remark))
                    
                    saved_flag = True

            else:
                
                item_group = request.POST.get(f'item_group_0')
                sub_grp = request.POST.get(f'sub_grp_0')
                
                sending_fabric = request.POST.get(f'item_code_0')
                
                print('item_group : ', item_group)
                print('sub_grp : ', sub_grp)
                print('sending_fabric : ', sending_fabric)
                
                for i in range(int(row_count)):
                    
                    rcving_fabric = request.POST.get(f'item_code_{i + 1}')
                    uom = request.POST.get(f'uom_{i + 1}')
                    qty = request.POST.get(f'qty_{i + 1}')
                    remark = request.POST.get(f'remark_{i+ 1}')
                    shrinkage = request.POST.get(f'shrinkage_{i+ 1}')
                    
                    print('rcving_fabric : ', rcving_fabric)
                    print('uom : ', uom)
                    print('qty : ', qty)
                    print('remark : ', remark)
                    
                    insert_dt = """ Insert into Sample_Request_Dt( Req_No, Item_Group, Item_SubGroup, Greige_Item, Uom_Id, Final_Item, Qty, Shrinkage, 
                                         Remarks )  
                                        values(%s, %s, %s, %s, %s, %s, %s, %s, %s) """
                        
                    cursor.execute(insert_dt, (req_no, item_group, sub_grp, sending_fabric, uom, rcving_fabric, qty, shrinkage, remark))
                    
                    saved_flag = True
                
        if saved_flag :
            messages.success(request, 'Data has been Saved Successfully')
        elif update_flag:
            messages.warning(request, 'Data has been updated Successfully')

        return redirect('SamplingRequestPage')