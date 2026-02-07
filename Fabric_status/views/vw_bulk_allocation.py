from django.views import View
from django.shortcuts import render, redirect
from django.db import connections, connection
import pandas as pd
from django.http import JsonResponse
from datetime import datetime
from django.contrib import messages

class BulkAllocationView(View):
    def get(self, request):
        
        if call:= request.GET.get('call'):
            if call == 'get_vendor':
                po_type = request.GET.get('po_type')
                
                if po_type not in ['G', 'P']:
                    po_type = 'G' if po_type == 'BULK_G' else 'P'
                    
                if po_type:
                    with connections['ORACLE'].cursor() as cursor:
                    
                        sql_vendor = """
                                        SELECT 
                                            DISTINCT M.VENDOR_CODE, V.VENDOR_NAME
                                        FROM 
                                            po_mt M
                                            JOIN APVENDOR_MT V ON M.VENDOR_CODE=V.VENDOR_CODE
                                        WHERE 
                                            M.PO_STATUS = 'I' AND M.PO_TYPE = %s AND IS_BULK = 'Y'
                                        ORDER BY 
                                            VENDOR_NAME """
                                                
                        cursor.execute(sql_vendor, (po_type, ))
                        dropdown_vendor = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    context = { 'dropdown_vendor' : dropdown_vendor }
                    
                    return JsonResponse(context, safe=False)
                
            elif call == 'get_po':
                
                po_type = 'G' if request.GET.get('po_type') == 'BULK_G' else 'P'
                vendor_code = request.GET.get('vendor_code')
                
                if vendor_code:
                    with connections['ORACLE'].cursor() as cursor:
                        sql_po = """    
                                    SELECT 
                                        M.VENDOR_CODE, V.VENDOR_NAME, M.PO_DATE, M.PO_NO 
                                    FROM 
                                        po_mt M
                                        JOIN APVENDOR_MT V ON M.VENDOR_CODE=V.VENDOR_CODE
                                    WHERE
                                        M.PO_STATUS = 'I' AND M.PO_STOP = 'N' AND M.IS_BULK = 'Y' AND M.PO_TYPE = %s
                                        AND M.VENDOR_CODE = %s
                                    ORDER BY 
                                        VENDOR_NAME  """
                                        
                        cursor.execute(sql_po , (po_type, vendor_code))
                        dropdown_po = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    context = { 'dropdown_po' : dropdown_po }
                    
                    return JsonResponse(context, safe=False)
                    
            elif call == 'get_po_item':
                po_no = request.GET.get('po_no')
                
                if po_no:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        sql_item = """    
                                        SELECT  DISTINCT 
                                            TO_CHAR(M.PO_DATE, 'YYYY-MM-DD') AS PO_DATE,
                                            M.PO_NO, D.ITEM_CODE
                                        FROM 
                                            po_mt M
                                            join po_dt d on m.po_no = d.po_no
                                        WHERE 
                                            M.PO_STATUS = 'I' AND M.po_no = %s
                                    """
                                
                        cursor.execute(sql_item, (po_no, ))
                        dropdown_item = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    context = { 'dropdown_item' : dropdown_item }
                    
                    return JsonResponse(context, safe=False)
                
            elif call == 'get_Rcv_qty':
                
                po_type = request.GET.get('po_type')
                po_no = request.GET.get('po_no')
                item_code = request.GET.get('item_code')
                
                if po_type and po_no and item_code:
                    
                    if po_type not in ['G', 'P']:
                        po_type = 'G' if po_type == 'BULK_G' else 'P'
                        
                    with connections['ORACLE'].cursor() as cursor:
                        
                        # -------------------- [ PO Qty for an Item ] --------------------------
                        sql_po_qty = """ SELECT SUM(QUANTITY) AS PO_QTY FROM  PO_DT WHERE PO_NO = %s AND ITEM_CODE = %s """
                        cursor.execute(sql_po_qty, (po_no, item_code))
                        po_qty = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        # ----------------------- [ Receive Qty ] ---------------------
                        sql_rcv = """ select NVL(SUM(RD.QTY), 0) AS QTY 
                                            from RECEIVE_MT R
                                            JOIN RECEIVE_DT RD ON R.RCV_NO = RD.RCV_NO 
                                            -- JOIN RCV_ORD_DT RD ON R.RCV_NO = RD.RCV_NO 
                                            -- JOIN ORDER_REQ O ON RD.ORDER_No = O.ORDER_NO AND ITEM_GROUP = 'FABRIC'
                                        where RD.PO_NO = %s AND RD.ITEM_CODE = %s  """
                                        
                        cursor.execute(sql_rcv, (po_no, item_code))
                        rcv_data = cursor.fetchone()[0]
                        
                        
                        # ----------------------- [ Return Qty ] ---------------------                     
                        sql_rtn = """ SELECT 
                                            NVL(SUM(RD.QTY_RET_OK), 0) + 
                                            NVL(SUM(RD.QTY_RET_REJECT), 0) + 
                                            NVL(SUM(RD.QTY_RET_DISPUTED), 0) AS RETURN_QTY
                                        FROM 
                                            RETURN_DT RD
                                        JOIN 
                                            RETURN_MT RM ON RD.RTN_NO = RM.RTN_NO
                                        --JOIN 
                                        --    ORDER_REQ O ON O.ORDER_NO = RD.ORDER_NO AND O.ITEM_CODE = RD.ITEM_CODE AND O.ITEM_GROUP = 'FABRIC'
                                        JOIN 
                                            ITEM_MT I ON I.ITEM_CODE = RD.ITEM_CODE
                                        WHERE 
                                            RD.PO_NO = %s 
                                            AND RD.ITEM_CODE = %s
                                """
                                        
                        cursor.execute(sql_rtn, (po_no, item_code))
                        return_data = cursor.fetchone()[0]
                        
                        cursor.close()
                        
                    with connection.cursor() as cursor:
                        
                        sql_allocate = """ Select ISNULL(SUM(Allocate_Qty), 0) as Allocate_Qty 
                                                from Bulk_Allocation_Mt where PO_No = %s
                                                    and Item_Code = %s """
                        cursor.execute(sql_allocate, (po_no, item_code))
                        allocate_qty = cursor.fetchone()[0]
                        
                    final_qty = rcv_data - return_data
                    bal_qty = final_qty - allocate_qty
                    
                    context = { 'po_qty' : po_qty, 'final_qty' : final_qty, 'allocate_qty' : allocate_qty, 'bal_qty' : bal_qty }
                    return JsonResponse(context, safe=False)
                
            elif call == 'table_data':
                
                item_code = request.GET.get('item_code')
                po_no = request.GET.get('po_no')
                
                if item_code:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        sql_grid = """ SELECT R.STYLE_NO, R.ORDER_NO, O.BUYER_CODE, B.BUYER_NAME, R.REQ_QUANTITY, R.ADJUSTED_QUANTITY, R.ITEM_CODE
                                            FROM ORDER_REQ R
                                            Join Order_St_MT O ON R.ORDER_NO = O.ORDER_NO  and R.STYLE_NO = O.STYLE_NO --- and O.Shipped_Status = 'I'
                                            JOIN BUYER_MT B ON O.BUYER_CODE = B.BUYER_CODE
                                            where Item_Code = %s 
                                            Order By B.BUYER_NAME """
                        
                        cursor.execute(sql_grid, (item_code, ))
                        grid_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        print('grid_data :', grid_data)
                        
                        cursor.close()
                        
                    with connection.cursor() as cursor:
                        
                        sql_saved = """ Select BUYER_CODE, STYLE_NO, ORDER_NO, SUM(ALLOCATE_QTY) AS ALLOCATE_QTY
                                            from Bulk_Allocation_Mt
                                            where PO_No = %s and Item_Code = %s
                                            Group by
                                            BUYER_CODE, STYLE_NO, ORDER_NO """
                                            
                        cursor.execute(sql_saved, (po_no, item_code))
                        saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                    
                    if saved_data and grid_data:
                        
                        df_grid = pd.DataFrame(grid_data)
                        df_saved = pd.DataFrame(saved_data)
                        
                        df_merged = df_grid.merge(df_saved, on=["BUYER_CODE", "STYLE_NO", "ORDER_NO"], how='left')
                        df_merged['ALLOCATE_QTY'] = df_merged['ALLOCATE_QTY'].fillna(0)
                        df_merged['REQ_QUANTITY'] = df_merged['REQ_QUANTITY'].fillna(0)
                        df_merged['BALANCE_ALLOCATE'] = df_merged['REQ_QUANTITY'] - df_merged['ALLOCATE_QTY']
                        
                    elif grid_data:
                        # If no saved data, just convert grid_data to DataFrame and add ALLOCATE_QTY=0
                        df_merged = pd.DataFrame(grid_data)
                        df_merged['ALLOCATE_QTY'] = 0
                        # df_merged['REQ_QUANTITY'] = df_merged['REQ_QUANTITY'].fillna(0)
                        df_merged['BALANCE_ALLOCATE'] = df_merged['REQ_QUANTITY'] - df_merged['ALLOCATE_QTY']
                        
                    else:
                        df_merged = pd.DataFrame([])
                    
                    context = { 'grid_data' : df_merged.to_dict(orient='records') }
                    return JsonResponse(context, safe=False)

        context = {
            'base_rights' : request.base_rights,
            'show_input_block' : True,
        }
        
        return render(request, 'bulk_allocation.html', context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        po_no = request.POST.get('po_no')
        item_code = request.POST.get('item_code')
        
        row_count = request.POST.get('row_count')
        
        saved_flag = False
        
        with connection.cursor() as cursor:
                    
            for i in range(int(row_count)):
                buyer_code = request.POST.get(f'buyer_code_{i}')
                style_no = request.POST.get(f'style_no_{i}')
                order_no = request.POST.get(f'order_no_{i}')
                allocate_qty = request.POST.get(f'allocate_qty_{i}') or 0
                
                if float(allocate_qty) > 0:
                    
                    sql_id = """ Select ISNULL(MAX(Bulk_Allocate_Id) + 1 , 1) AS Bulk_Allocate_Id from Bulk_Allocation_Mt """
                    cursor.execute(sql_id)
                    allocate_id = cursor.fetchone()[0]
                    
                    sql_insert = """ Insert into Bulk_Allocation_Mt (Bulk_Allocate_Id, PO_No, Item_Code, Buyer_Code, Style_No, Order_No, 
                                            Allocate_Qty, Entry_By, Entry_On) Values(%s, %s, %s, %s, %s, %s, %s, %s, %s ) """
                                            
                    cursor.execute(sql_insert, (allocate_id, po_no, item_code, buyer_code, style_no, order_no, allocate_qty, entry_by, entry_on))
                    saved_flag = True
                    
            
            if saved_flag:
                messages.success(request, 'Data has been saved successfully')
          
        return redirect('RawBulkAllocationPage')