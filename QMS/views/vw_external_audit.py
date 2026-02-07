from django.views import View
from django.shortcuts import render , redirect
from django.db import connections, connection
from Database.models import *
from django.db.models import F
from django.http import JsonResponse
from datetime import datetime
from django.core.files.storage import FileSystemStorage
from django.conf import settings
import os
from django.contrib import messages

class ExternalAuditView(View):
    def get(self,request):
        
        dropdown_units = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
                                user_id = request.session.get('userid')).values("unit_code",
                                    unit_name = F('unit_code__unit_name')).order_by('unit_code__unit_name')
                                                            
        dropdown_buyers = GlobalPermissions.objects.filter(deleted = False, perm_type = "Buyer",
                    user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                        buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        
        
        with connection.cursor() as cursor:
            
            sql_audit = """ select Party_Code, Party_Name from Audit_Party where Active = 1 order by Party_Name """
            cursor.execute(sql_audit)
            audit_vendor = [{cursor.description[i][0]:value for i, value in enumerate(row)} for row in cursor.fetchall()]

            if calls:= request.GET.get('calls'):
                if calls == 'get_data':
                    audit_no = request.GET.get('audit_id')
                    
                    if audit_no:
            
                        sql_update = """ select AUDIT_TYPE, Party_Code, AUDIT_DATE, BUYER_CODE, STYLE_NO, ORDER_NO, BUYER_STYLE_NO, UNIT_CODE, QTY, INSP_TYPE,
                                        AUDIT_RESULT, REMARKS, FILE_NAME, FILE_NAME2 from final_inspection_Ext WHERE Audit_No = %s """
                                        
                        cursor.execute(sql_update,(audit_no,))
                        update_data = [{cursor.description[i][0]:value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(update_data,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
            
            sql_inspType = """ select ID,INSEPCTION_TYPE from INSPECTION_TYPE where STATTUS = 1 and Active = 1  ORDER BY INSEPCTION_TYPE ASC """
            cursor.execute(sql_inspType)
            Inspection_Type = [{cursor.description[i][0]:value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        

        if call:= request.GET.get('call'):
            if call == 'get_style':
                buyer = request.GET.get('buyer')
                unit_code = request.GET.get('unit_code')
                
                if buyer and unit_code:
                    
                    with connection.cursor() as cursor:
                        
                        sql_styleNo = """ Select DISTINCT P.STYLE_NO
                                                from PPC_ALLOCATE AS P
                                                Join appsdata.dbo.order_st_mt O On P.STYLE_NO COLLATE SQL_Latin1_General_CP1_CI_AS = O.STYLE_NO 
                                                and P.Order_No COLLATE SQL_Latin1_General_CP1_CI_AS = O.ORDER_NO and O.SHIPPED_STATUS = 'I'
                                                where P.Buyer_Name = %s and P.Planning_Unit = %s """
                        cursor.execute(sql_styleNo, (buyer, unit_code))
                        dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
            
                    return JsonResponse(dropdown_styleNo,safe=False)
                
                else:
                    return JsonResponse([],safe=False)
                
                
            elif call == 'get_order':
                buyer = request.GET.get('buyer')
                style_no = request.GET.get('style_no')
                
                if buyer and style_no:
                    
                    with connections['ORACLE'].cursor() as cursor:
                        
                        dropdown_sqlorderNo = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{buyer}' and STYLE_NO = '{style_no}' """
                        cursor.execute(dropdown_sqlorderNo)
                        dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        cursor.close()
                        
                        return JsonResponse(dropdown_OrderNo,safe=False)
                    
                else:
                    return JsonResponse([],safe=False)
        

        
        context = {
            "show_input_block": True,
            'dropdown_buyers': dropdown_buyers,
            'dropdown_units': dropdown_units,
            'Inspection_Type': Inspection_Type,
            'audit_vendor' : audit_vendor,
            'base_rights': request.base_rights,
        }
        
        return render(request,'external_audit.html',context)
    
    def post(self,request):
        
        # Define the upload folder
        UPLOAD_FOLDER = os.path.join('assets', 'static', 'media', 'Audit', 'EXT_Audit')

        # Create FileSystemStorage object
        fs = FileSystemStorage(location=os.path.join(settings.BASE_DIR, UPLOAD_FOLDER))
        
        audit_no = request.POST.get('audit_id')
        audit_type = request.POST.get('audit_type')
        audit_by = request.POST.get('audit_by')
        audit_date = request.POST.get('audit_date')
        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        buyer_style_no = request.POST.get('buyer_style_no')
        unit_code = request.POST.get('unit_code')
        audit_qty = request.POST.get('audit_qty')
        inspection_type = request.POST.get('inspection_type')
        audit_result = request.POST.get('audit_result')
        remarks = request.POST.get('remarks')
        file_name = request.FILES.get('attachment1')
        file_name2 = request.FILES.get('attachment2')
        entry_date = datetime.now()
        entry_by = request.session.get('userid')
    
        current_date = datetime.now().strftime("%d%m%y")
        
        # Check if file_name and file_name2 is uploaded
        if file_name and file_name2:
            # Save the file and get the file path
            file_name = fs.save(file_name.name, file_name)  # Save the file in the EXT_Audit folder
            file_path1 = fs.url(file_name)  # Get the relative URL of the saved file
            
            file_name2 = fs.save(file_name2.name, file_name2)
            file_path2 = fs.url(file_name2)
        
        elif file_name:
            file_name = fs.save(file_name.name, file_name)
            file_path1 = fs.url(file_name)
            
            file_path2 = None
            
        elif file_name2:
            file_path1 = None
            
            file_name2 = fs.save(file_name2.name, file_name2)
            file_path2 = fs.url(file_name2)
            
        else:
            file_path1 = None
            file_path2 = None
        
        with connection.cursor() as cursor:
            
            if not audit_no:
                
                is_exists = """ select * from final_inspection_Ext where BUYER_CODE = %s AND STYLE_NO = %s AND ORDER_NO = %s AND AUDIT_TYPE = %s AND AUDIT_RESULT <> 'P' AND INSP_TYPE = %s  """
                cursor.execute(is_exists,(buyer_code, style_no, order_no, audit_type, inspection_type))
                record = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if not record:
                    
                    id_fetch = """ SELECT ISNULL(MAX(CAST(SUBSTRING(AUDIT_NO, LEN(AUDIT_NO) - CHARINDEX('/', REVERSE(AUDIT_NO)) + 2, 
                                    LEN(AUDIT_NO)) AS INT)), 0) + 1 AS Max_Value FROM FINAL_INSPECTION_EXT """

                    cursor.execute(id_fetch)
                    id_tuple = cursor.fetchone()
                    id_value = id_tuple[0]
                    
                    audit_no = f"FA/{current_date}/{id_value}"
                    
                    insert = """ insert into final_inspection_Ext(AUDIT_NO, AUDIT_TYPE, PARTY_CODE, AUDIT_DATE, BUYER_CODE, STYLE_NO, ORDER_NO, UNIT_CODE, QTY, INSP_TYPE,
                                    AUDIT_RESULT, REMARKS, FILE_NAME, FILE_NAME2, ENTRY_BY, ENTRY_DATE) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """
                                    
                    cursor.execute(insert,(audit_no, audit_type,audit_by, audit_date, buyer_code, style_no, order_no, unit_code, audit_qty, inspection_type, audit_result, remarks, 
                                        file_path1, file_path2, entry_by, entry_date))
                    
                    messages.success(request,'Data has been Saved Successfully')
                    
                else:
                    
                    messages.warning(request,f'Record for the OrderNo {order_no} already exists.')
                
            else:
                
                update_query = """ 
                    UPDATE final_inspection_Ext SET AUDIT_TYPE = %s, PARTY_CODE =%s, AUDIT_DATE = %s, BUYER_CODE = %s, STYLE_NO = %s, ORDER_NO = %s, UNIT_CODE = %s, 
                        QTY = %s, INSP_TYPE = %s, AUDIT_RESULT = %s, REMARKS = %s, ENTRY_BY = %s, ENTRY_DATE = %s 
                    WHERE 
                        AUDIT_NO = %s
                """

                cursor.execute(update_query, (
                    audit_type,audit_by, audit_date, buyer_code, style_no, order_no, unit_code, audit_qty, 
                    inspection_type, audit_result, remarks, entry_by, entry_date, audit_no
                ))
                
                if file_path1:

                    update_img = """ UPDATE final_inspection_Ext SET FILE_NAME = %s 
                                        WHERE AUDIT_NO = %s and (FILE_NAME2 <> %s OR FILE_NAME2 IS NULL) """
                                        
                    cursor.execute(update_img, (file_path1, audit_no, file_path1))
                    
                if file_path2:
                    
                    update_img = """ UPDATE final_inspection_Ext SET FILE_NAME2 = %s 
                                        WHERE AUDIT_NO = %s and (FILE_NAME2 <> %s OR FILE_NAME2 IS NULL) """
                                        
                    cursor.execute(update_img, (file_path2, audit_no, file_path2))
                    
                messages.warning(request,'Data has been Updated Successfully')

            cursor.close()
        
        return redirect('ExternalAuditPage')