from django.shortcuts import render , redirect
from django.views import View
from django.db import connections, connection
from django.http import JsonResponse
from Database.models import *
from django.contrib import messages
from django.db.models import F
from datetime import datetime

class InternalCPImportView(View):
    def get(self,request):
    
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')

        if call := request.GET.get('call'):
            if call == 'get_styles':
                
                buyer_code = request.GET.get('buyer_code')
                
                with connection.cursor() as cursor:
                    
                    # ------------------ [ Style No in Dropdown ] ------------------
                    sql_style = """ select DISTINCT I.STYLE_NO FROM Internal_CP_Mt I
                                        JOIN APPSDATA.DBO.ORDER_ST_MT O ON I.ORDER_NO = O.ORDER_NO AND O.SHIPPED_STATUS = 'I'
                                        where TRIM(I.BUYER_CODE) = %s 
                                        ORDER BY I.STYLE_NO """
                    cursor.execute(sql_style, (buyer_code, ))
                    dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'dropdown_styleNo' : dropdown_styleNo }
                    
                    return JsonResponse(context, safe=False)
                    
            elif call == 'get_order':
                
                buyer_code = request.GET.get('buyer_code')
                style_no = request.GET.get('style_no')
                
                with connections['ORACLE'].cursor() as cursor:
                    
                    # --------------- [ Order No in Dropdown ] -----------------
                    sql_order = """ select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = %s and STYLE_NO = %s ORDER BY ORDER_NO """
                    cursor.execute(sql_order, (buyer_code, style_no))
                    dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'dropdown_OrderNo' : dropdown_OrderNo }
                    
                    return JsonResponse(context, safe=False)
                
            elif call == 'get_item':
                
                buyer_code = request.GET.get('buyer_code')
                style_no = request.GET.get('style_no')
                order_no = request.GET.get('order_no')
                
                with connections['ORACLE'].cursor() as cursor:
                    
                    # --------------- [ Item Code in Dropdown ] -----------------
                    sql_item = """ SELECT style_no, order_no, item_code, sum(patt_adj_quantity) 
                                FROM MERCH_ORDER_COLOR_DT 
                                WHERE ORDER_NO IN(SELECT ORDER_NO FROM ORDER_ST_MT WHERE TRIM(BUYER_CODE) = %s AND STYLE_NO = %s AND  ORDER_NO = %s)
                                AND ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC') AND PATT_ADJ_QUANTITY > 0
                                group by 
                                 style_no, order_no, item_code
                            """
                    cursor.execute(sql_item, (buyer_code, style_no, order_no))
                    dropdown_Item = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'dropdown_Item' : dropdown_Item }
                    
                    return JsonResponse(context, safe=False)
                
            elif call == 'get_export_styles':
                
                buyer_code = request.GET.get('buyer_code')
                style_no = request.GET.get('style_no')
                order_no = request.GET.get('order_no')
                item_code = request.GET.get('item_code')
                
                with connection.cursor() as cursor:
                    
                    sql_export_style = """ select Order_No from Internal_CP_Mt where BUYER_CODE = %s AND Item_Code = %s """
                    cursor.execute(sql_export_style, (buyer_code, item_code))
                    export_style = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    style_no_list = [ row['Order_No'] for row in export_style]
                    style_no_str = ', '.join(f"'{o}'" for o in style_no_list)
                    
                with connections['ORACLE'].cursor() as cursor:
                    
                    # --------------- [ Item Code in Dropdown ] -----------------
                    oracle_export_style = f""" SELECT style_no, order_no, item_code, sum(patt_adj_quantity) 
                                        FROM MERCH_ORDER_COLOR_DT 
                                        WHERE Order_No NOT IN(SELECT ORDER_NO FROM ORDER_ST_MT WHERE ORDER_NO IN({style_no_str})) 
                                        AND ORDER_NO IN (SELECT ORDER_NO FROM ORDER_ST_MT WHERE SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{buyer_code}') 
                                        AND ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC' AND ITEM_CODE = '{item_code}') AND PATT_ADJ_QUANTITY > 0
                                        group by 
                                        style_no, order_no, item_code
                                    """
                    cursor.execute(oracle_export_style)
                    final_export_style = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'final_export_style' : final_export_style }
                    
                    return JsonResponse(context, safe=False)
 
        context = {
            "base_rights": request.base_rights,
            "show_input_block": True,
            "dropdown_buyer": dropdown_buyer,
        }
        return render(request,"internal_cp_import.html", context)
    
    def post(self , request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        item_code = request.POST.get('item_code')
        export_style = request.POST.getlist('export_style')
        
        is_saved = False
        
        with connection.cursor() as cursor:
            
            # ------------- [ fetch Mt Saved Record ] ------------------
            sql_fetch_Mt = """ Select * from Internal_CP_Mt 
                                where Buyer_Code = %s and Style_No = %s and Order_No = %s
                                and Item_Code = %s """
            
            cursor.execute(sql_fetch_Mt, (buyer_code, style_no, order_no, item_code))
            Mt_Record = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            for row in Mt_Record:
                
                # ------------- [ fetch Dt Saved Record ] ------------------
                sql_fetch_Dt = """ Select * from Internal_CP_Dt where CP_Id = %s """
                cursor.execute(sql_fetch_Dt, (row['CP_Id'], ))
                Dt_Record = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                print('Dt_Record : ', Dt_Record)
                
                for Val in export_style:
                    
                    # ------------- [ Calculate Next Cp_Id from Insertion ] ------------------
                    sql_mt_id = """ Select ISNULL(MAX(CP_Id) + 1, 1) AS CP_Id from Internal_CP_Mt """
                    cursor.execute(sql_mt_id)
                    Next_Mt_Id = cursor.fetchone()
                    
                    if Next_Mt_Id:
                        Next_Mt_Id = Next_Mt_Id[0]
                        
                        
                    sql_insert = """ Insert into Internal_CP_Mt(CP_Id, Activity_Seq, Buyer_Code, Style_No, Inq_style_No, Order_No, Color, CP_Type,
                                            Activity_Code, Item_Code, Fabric_Type, Entry_By, Entry_On, Importing_Style) 
                                            values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                            
                    cursor.execute(sql_insert,(Next_Mt_Id, row['Activity_Seq'], buyer_code, Val.split(',')[0], row['Inq_Style_No'], Val.split(',')[1], row['Color'], row['CP_Type'], 
                                               row['Activity_Code'], row['Item_Code'], row['Fabric_Type'], entry_by, entry_on, order_no))
                    
                    is_saved = True
                    
                    for item in Dt_Record:
                                            
                        cursor.execute("""
                            EXEC GetInternalCPDetails
                                @CP_Id = %s, 
                                @Style_No = %s,
                                @Order_No = %s,
                                @Item_Code = %s, 
                                @Process = %s,
                                @CP_Type = %s,
                                @Color = %s,
                                @Activity_Code = %s,
                                @DropdownValue = %s, 
                                @Completion_Date = %s, 
                                @Fabric_Type = %s,
                                @Entry_By = %s,
                                @Attached_Image = %s,
                                @Updated_By = %s,
                                @Status = %s
                                
                        """, [
                            Next_Mt_Id, Val.split(',')[0], Val.split(',')[1], item['Item_Code'], item['Process'], item['CP_Type'], item['Color'], item['Activity_Code'],
                            item['DropdownValue'], item['Completion_Date'], item['Fabric_Type'], entry_by, item['Attached_Image'], entry_by, item['Status']
                        ])       
                    
                    is_saved = True
            
        if is_saved:
            messages.success(request, 'Data has been Saved...')
    
        return redirect("InternalCPImportPage")