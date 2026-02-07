from django.shortcuts import render , redirect
from django.views import View
from django.db import connections, connection
from django.http import JsonResponse
from Database.models import *
from django.contrib import messages
from django.db.models import F
from datetime import datetime
from django.core.files.storage import FileSystemStorage
from django.conf import settings
import os

class InternalCPNLRView(View):
    def get(self,request):
        
        buyer = request.GET.get("buyer")
        style = request.GET.get('style_no')
        order = request.GET.get('order_no')
        
        rights_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code__app_buyer_code")
        rights_buyer = tuple([row['buyer_code__app_buyer_code'] for row in rights_buyer])
        rights_buyer_str = ",".join([f"'{buyer}'" for buyer in rights_buyer])
        
        cmt_person = Employee.objects.filter(active=True, empcode=request.session.get('userid')).values(user_desg=F('emp_dept__dept_name'))
        
        with connection.cursor() as cursor_1:
            
            selected_styles = []
            
            if buyer and style and order:
                
                sql_1 = """ select distinct o.style_no, o.order_no, m.Inq_Style_No,
                                CASE when m.inq_style_no is not null then 'red' end as Color
                                from appsdata.dbo.order_st_mt o 
                                left join Internal_CP_Mt m on o.style_no=m.Style_No and o.order_no=m.order_no 
                                where o.Buyer_Code = %s and o.STYLE_NO = %s and o.ORDER_NO = %s and o.SHIPPED_STATUS='I'
                                and m.inq_style_no is not null """
                                
                cursor_1.execute(sql_1,(buyer, style, order))
                selected_styles = [{cursor_1.description[i][0]: value for i,value in enumerate(row)} for row in cursor_1.fetchall()]
                
                if not selected_styles:
                    
                    # sql_2 = """ select Distinct Style_No as Inq_Style_No from Sample_Inquiry_Mt where Buyer_Code = %s and Is_Drop = 0 order by Style_No """
                    sql_2 = """ select Distinct Style_No as Inq_Style_No from Sample_Inquiry_Mt where Buyer_Code = %s and Order_No LIKE %s and Is_Drop = 0 order by Style_No """
                    
                    # sql_2 = """ SELECT DISTINCT S.Style_No AS Inq_Style_No, I.Inq_style_no,
                    #                 CASE WHEN S.Style_No = I.Inq_style_no THEN 'RED' END AS COLOR
                    #                 FROM Sample_Inquiry_Mt S
                    #                 LEFT JOIN Internal_CP_Mt I
                    #                     ON S.Style_No COLLATE SQL_Latin1_General_CP1_CI_AS = I.Inq_style_no COLLATE SQL_Latin1_General_CP1_CI_AS
                    #                 WHERE S.Buyer_Code = %s AND S.Is_Drop = 0
                    #                 ORDER BY S.Style_No  """
                                     
                    cursor_1.execute(sql_2,(buyer, f"%{order}%"))
                    selected_styles = [{cursor_1.description[i][0]: value for i,value in enumerate(row)} for row in cursor_1.fetchall()]
            
            
            cursor_1.close()

        # ---------------- [ Column of selecting the activity ] -------------------

        if column:= request.GET.get('column'):
            if column == 'get_columns':
                activity = request.GET.get('activity')
                item_code = request.GET.get('item')
                cp_type = request.GET.get('cp_type')
                color = request.GET.get('color')
                
                with connection.cursor() as cursor:
                    
                    # ========================= [ Getting Inputs/Sub-Rows for a particular activity ] =============================
                    sql = f""" select * from Input_Generation I
                                    join FabricActivity f on I.Description = f.Code_Id
                                    where I.Menu_code = 'MU0081' and I.Description = '{activity}' and I.Active = 1 order by I.Seq_No """
                    cursor.execute(sql)
                    dynamic_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    
                    sql_fetch = f""" select dt.*
                                    ,(select top 1 Remark from Internal_CP_Remark where CP_Dt_Id = dt.Id order by Entry_On desc) Remark
                                    from Internal_CP_Mt mt 
                                    join Internal_CP_Dt dt on mt.CP_Id = dt.CP_Id
                                    where 
                                        mt.Buyer_Code = '{buyer}' and mt.Style_No = '{style}' and mt.Order_No = '{order}' 
                                        and dt.Item_Code = '{item_code}' and dt.CP_Type = '{cp_type}' and dt.Activity_Code = '{activity}' AND dt.Color = '{color}' """
                    
                    cursor.execute(sql_fetch)
                    saved_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    # ======================= [ Getting Vendor Code to Show in Dropdown ] ======================
                    sql_vendor = """ select Vendor_Code,VENDOR_NAME from APPSDATA.dbo.APVENDOR_MT where VEN_ACTIVE = 'Y' order by VENDOR_NAME """
                    cursor.execute(sql_vendor)
                    vendor_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
                    # ==================== [ Getting the Holiday Dates for increment if target date lies on a holiday ] ===================
                    cursor.execute(""" 
                            Exec Proc_BindData
                            @flag = %s 
                            """,['BindHoliday'])
                    
                    off_days = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                    # ========================== [ Data Conversion to show the Input As per the Requirement ] ====================
                    result = []
                    for row in dynamic_data:
                        is_exists = False
                        for val in result:
                            if row['Field_Title'] == val['Field_Title'] and row['Description'] == val['Description']:
                                is_exists = True
                                if row['Field_Type'] and row['Field_Type_1']:
                                    val['Details'].append({
                                        'Field_Type': row['Field_Type'],
                                        'Field_Value': row['Field_Value'],
                                        'Mandatory': row['Mandatory'],
                                        'Responsible': row['Responsible'],
                                    })
                                    val['Remarks'].append({
                                        'Field_Type1': row['Field_Type_1'],
                                        'Field_value1': row['Field_value_1'],
                                        'Mandatory1': row['Mandatory_1'],
                                        'Responsible1': row['Responsible_1'],
                                    })
                                elif row['Field_Type'] and not row['Field_Type_1']:
                                    val['Details'].append({
                                        'Field_Type': row['Field_Type'],
                                        'Field_Value': row['Field_Value'],
                                        'Mandatory': row['Mandatory'],
                                        'Responsible': row['Responsible'],
                                    })
                                elif row['Field_Type_1'] and not row['Field_Type']:
                                    val['Remarks'].append({
                                        'Field_Type1': row['Field_Type_1'],
                                        'Field_value1': row['Field_value_1'],
                                        'Mandatory1': row['Mandatory_1'],
                                        'Responsible1': row['Responsible_1'],
                                    })
                                    
                        if not is_exists:
                            if row['Field_Value'] != 'APVendorMt':
                                result.append({
                                    'Seq_No': row['Seq_No'],
                                    'Field_Title': row['Field_Title'],
                                    'Field_id': row['Field_id'],
                                    'Description': row['Description'],
                                    'Concern' :row['Responsible'],
                                    'Details': [{
                                        'Field_Type': row['Field_Type'],
                                        'Field_Value': row['Field_Value'],
                                        'Mandatory': row['Mandatory'],
                                        'Responsible': row['Responsible'],
                                    }],
                                    'Remarks': [{
                                        'Field_Type1': row['Field_Type_1'],
                                        'Field_value1': row['Field_value_1'],
                                        'Mandatory1': row['Mandatory_1'],
                                        'Responsible1': row['Responsible_1'],
                                    }]
                                })
                            else:
                                vendor_names = ', '.join([vend['VENDOR_NAME'] for vend in vendor_data])  # Join vendor names into a single string
                                    
                                result.append({
                                    'Seq_No': row['Seq_No'],
                                    'Field_Title': row['Field_Title'],
                                    'Field_id': row['Field_id'],
                                    'Description': row['Description'],
                                    'Concern' :row['Responsible'],
                                    'Details': [{
                                        'Field_Type': row['Field_Type'],
                                        'Field_Value': vendor_names,
                                        'Mandatory': row['Mandatory'],
                                        'Responsible': row['Responsible'],
                                    }],
                                    'Remarks': [{
                                        'Field_Type1': row['Field_Type_1'],
                                        'Field_value1': row['Field_value_1'],
                                        'Mandatory1': row['Mandatory_1'],
                                        'Responsible1': row['Responsible_1'],
                                    }]
                                })
                        
                    cursor.close()
                    
                    context = {
                        'saved_data': saved_data,
                        'result': result,
                        'off_days': off_days
                    }
                    
                    return JsonResponse(context,safe=False)

        
        # ================== [ ORACLE CONNECTION ] ===========================
        
        with connections['ORACLE'].cursor() as cursor:
            
            # --------------- [ Buyers in Dropdown ] -----------------
            
            # dropdown_sqlbuyer = f"""select DISTINCT BUYER_NAME,BUYER_CODE FROM BUYER_MT  ORDER BY  BUYER_NAME"""
            dropdown_sqlbuyer = f""" SELECT DISTINCT BUYER_NAME, TRIM(BUYER_CODE) AS BUYER_CODE FROM BUYER_MT where buyer_name <>'DUMMY' AND TRIM(BUYER_CODE) IN ({rights_buyer_str}) ORDER BY  BUYER_NAME """
            cursor.execute(dropdown_sqlbuyer)
            dropdown_buyer = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # --------------- [ Style No in Dropdown ] -----------------
            
            dropdown_sqlstyleNo = f"""select DISTINCT STYLE_NO FROM order_st_mt where SHIPPED_STATUS ='I' and TRIM(BUYER_CODE) = '{buyer}' """
            cursor.execute(dropdown_sqlstyleNo)
            dropdown_styleNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # --------------- [ Order No in Dropdown ] -----------------
            
            dropdown_sqlorderNo = f""" select DISTINCT ORDER_NO FROM order_st_mt where SHIPPED_STATUS = 'I' AND TRIM(BUYER_CODE) = '{buyer}' and STYLE_NO = '{style}' """
            cursor.execute(dropdown_sqlorderNo)
            dropdown_OrderNo = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
            # ===================== [ Ajax ] ==================================
            
        if call:= request.GET.get('call'):       
            
            # ----------------------- [ Item Code ] ------------------------  
            if call == 'get_image':
                style_no = request.GET.get('style_no')
                
                if style_no:
                    
                    with connection.cursor() as cursor:

                        sql_img = """ select Final_Garment_Pic from Design_Dt where Style_No  = %s """
                        cursor.execute(sql_img,(style_no,))
                        
                        image = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        cursor.close()
                        
                        return JsonResponse(image,safe=False)
            
             
                    
            if call == 'get_data':
                
                buyerName = request.GET.get('buyerName')
                StyleNo = request.GET.get('StyleNo')
                OrderNo = request.GET.get('OrderNo')

                with connections['ORACLE'].cursor() as cursor:
                
                    sql = f""" SELECT style_no, order_no, item_code, sum(patt_adj_quantity) 
                                FROM MERCH_ORDER_COLOR_DT 
                                WHERE ORDER_NO IN(SELECT ORDER_NO FROM ORDER_ST_MT WHERE TRIM(BUYER_CODE) ='{buyerName}' AND STYLE_NO='{StyleNo}' AND  ORDER_NO ='{OrderNo}')
                                AND ITEM_CODE IN(SELECT ITEM_CODE FROM ITEM_MT WHERE ITEM_GROUP='FABRIC') AND PATT_ADJ_QUANTITY > 0
                                group by 
                                 style_no, order_no, item_code
                            """
                    cursor.execute(sql)
                    data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    cursor.close()
                
                with connection.cursor() as cursor:
                    
                    sql = """ select distinct dt.Item_Code, dt.Fabric_Type, dt.CP_Id, dt.CP_Type, dt.Color, dt.Activity_Code, F.Activity_Name, mt.Buyer_code, mt.Style_No, mt.Activity_Seq, mt.Order_No 
                                    from Internal_CP_Mt mt 
                                    join Internal_CP_Dt dt on dt.CP_Id = mt.CP_Id 
                                    join FabricActivity F on mt.Activity_Code = F.Code_Id
                                    where mt.Buyer_Code = %s and mt.Style_No = %s and mt.Order_No = %s order by dt.CP_Id """
                                    
                    # sql = """ select * from Internal_CP_Mt mt
                    #             join FabricActivity F on mt.Activity_Code = F.Code_Id
                    #             where mt.Buyer_Code = %s and mt.Style_No = %s and mt.Order_No = %s """
                    # cursor.execute(sql,(buyer,style,order))
                                    
                    cursor.execute(sql,(buyer,style,order))
                    fabric_dtls = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    # new_Data = []
                    # for row in fabric_dtls:
                    #     is_exists = False
                    #     for val in new_Data:
                    #         if (
                    #                 row['Buyer_code'] == val['Buyer_code'] and 
                    #                 row['Style_No'] == val['Style_No'] and 
                    #                 row['Order_No'] == val['Order_No'] and 
                    #                 row['Item_Code'] == val['Item_Code']
                    #             ):
                                
                    #             is_exists = True
                    #             val['CP_Type'].append(row['CP_Type'])
                    #             val['Activity'].append({
                    #                 'Activity_Code': row['Activity_Code'],
                    #                 'Activity_Name': row['Activity_Name'],
                    #             })
                        
                    #     if not is_exists:
                    #         new_Data.append({
                    #             'Buyer_code': row['Buyer_code'],
                    #             'Style_No': row['Style_No'],
                    #             'Order_No': row['Order_No'],
                    #             'Item_Code': row['Item_Code'],
                    #             'Fabric_Type': row['Fabric_Type'],
                    #             'Color': row['Color'],
                    #             'CP_Type': [row['CP_Type']],
                    #             'Activity': [{
                    #                 'Activity_Code': row['Activity_Code'],
                    #                 'Activity_Name': row['Activity_Name'],
                    #             }]
                    #         })
                    
                context = {
                    'fabric_dtls': fabric_dtls,
                    'data': data
                }
                return JsonResponse(context,safe=False)
            
            # ---------------- [ Case if not matches the if condition ] -------------------
            
            else:
                return JsonResponse([],safe=False)
            
        # ================== [ Default Data ] ============================
        fab_Activity = FabricActivity.objects.filter(active=True).values("activity_code","activity_name",'code_id').order_by('seq_no')
        dynamic_data = ''
            
        context = {
            "show_input_block": True,
            "dropdown_buyer":dropdown_buyer,
            "dropdown_styleNo":dropdown_styleNo,
            "dropdown_OrderNo":dropdown_OrderNo,
            "fab_Activity":fab_Activity,
            'dynamic_data': dynamic_data,
            'cmt_person': cmt_person,
            "base_rights": request.base_rights,
            'selected_styles': selected_styles,
        }
        return render(request,"internal_cp_nlr.html",context)
    
    def post(self , request):
        
        # Define the upload folder
        UPLOAD_FOLDER = os.path.join('assets', 'static', 'media', 'Internal_CP')

        # Create FileSystemStorage object
        fs = FileSystemStorage(location=os.path.join(settings.BASE_DIR, UPLOAD_FOLDER))
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        Updated_By = request.session.get('userid')
        
        buyer = request.POST.get('buyer')
        style = request.POST.get('style_no')
        order = request.POST.get('order_no')
        inq_style_no = request.POST.get('selected_styles')
        
        items_no = request.POST.get('items_no') # to get the item_code Count for the selected Order_No
        
        for i in range(int(items_no)):
            
            item_code = request.POST.get(f'item_code_{i}')
            Cp_Type = request.POST.get(f'cp_type_{i}')
            Color = request.POST.get(f'color_{i}')
            activity = request.POST.get(f'activity_name_2_{i}') or request.POST.get(f'activity_name_1_{i}') or request.POST.get(f'activity_name_{i}')
            fab_type = request.POST.get(f'fab_type_{i}')
            
            if activity and Color and fab_type:
                
                with connection.cursor() as cursor:
                    
                    # --------------------------- [ Get Cp_Id for the selected Where Conditions ] ---------------------------
                    sql_exists = """ Select CP_Id from Internal_CP_Mt where Buyer_Code = %s and Style_No = %s and Order_No = %s and item_code = %s
                                        and Color = %s and CP_Type = %s and Activity_Code = %s """
                    
                    cursor.execute(sql_exists,(buyer, style, order, item_code, Color, Cp_Type, activity))
                    data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    if not data:
                        
                        # --------------------------- [ Fetch latest Cp_Id if exists Records ] ---------------------------
                        sql = """ Select CP_Id from Internal_CP_Mt order by CP_Id desc """
                        cursor.execute(sql)
                        data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        # --------------------------- [ Generate the initital CP_Id & activity_seq (if not records in table) ] ---------------------------
                        if not data:
                            CP_Id = 1
                            activity_seq = 1
                            
                        else:
                            
                            # --------------------------- [ Generate next Cp_Id & Activity_Seq ] ---------------------------
                            CP_Id =  int([row['CP_Id'] for row in data][0]) + 1
                            
                            aaaa = """ Select Activity_Seq from Internal_CP_Mt 
                                            where Buyer_Code = %s and Style_No = %s and Order_No = %s and item_code = %s
                                                and CP_Type = %s order by Activity_Seq desc """
                                        
                            cursor.execute(aaaa,(buyer,style,order,item_code,Cp_Type))
                            reason = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            
                            if not reason:
                                activity_seq = 1
                            else:
                                activity_seq = int([row['Activity_Seq'] for row in reason][0]) + 1
                            
                        # --------------------------- [ Insert data in Mt Table ] ---------------------------
                        sql_insert = """ insert into Internal_CP_Mt(CP_Id, Activity_Seq, Buyer_Code, Style_No, Inq_style_No, Order_No, Color, CP_Type,
                                                Activity_Code, Item_Code, Fabric_Type, Entry_By, Entry_On) 
                                                values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                        cursor.execute(sql_insert,(CP_Id, activity_seq, buyer, style, inq_style_no,  order, Color, Cp_Type, activity, item_code, fab_type, entry_by, 
                                                    entry_on))
                            
                    else:
                        
                        # --------------------------- [ Get Cp_Id for Updation ] ---------------------------
                        CP_Id = [row['CP_Id'] for row in data][0]
                

                    if activity:
                        
                        # ------------- [ Get Order_No Whose Record in Imported from another Style ] --------------
                        sql_importing = """ SELECT DISTINCT order_no COLLATE SQL_Latin1_General_CP1_CI_AS AS Related_ISH
                                                FROM Internal_CP_mt
                                                WHERE importing_style = (
                                                        SELECT Distinct importing_style COLLATE SQL_Latin1_General_CP1_CI_AS
                                                        FROM Internal_CP_mt
                                                        WHERE order_no = %s COLLATE SQL_Latin1_General_CP1_CI_AS
                                                    )
                                                    OR importing_style = %s COLLATE SQL_Latin1_General_CP1_CI_AS

                                                UNION

                                                SELECT DISTINCT importing_style COLLATE SQL_Latin1_General_CP1_CI_AS AS Related_ISH
                                                FROM Internal_CP_mt
                                                WHERE order_no = %s COLLATE SQL_Latin1_General_CP1_CI_AS
                                                OR order_no IN (
                                                        SELECT order_no COLLATE SQL_Latin1_General_CP1_CI_AS
                                                        FROM Internal_CP_mt
                                                        WHERE importing_style = %s COLLATE SQL_Latin1_General_CP1_CI_AS
                                                    ); """
                        cursor.execute(sql_importing, (order, order, order, order ))
                        importing_style = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        importing_style_list = [row['Related_ISH'] for row in importing_style if row['Related_ISH'] != None] + [order]
                        
                        # print(len(importing_style_list))
                        # print('hello : ', importing_style_list)
                        
                        activities = request.POST.get(f'binding_activities_{i}') # Count of each item_Code's Activities binding
                        
                        
                        for each_order in importing_style_list:
                            
                            sql_exists = """ Select CP_Id from Internal_CP_Mt where Buyer_Code = %s and Order_No = %s and item_code = %s
                                        and Color = %s and CP_Type = %s and Activity_Code = %s """
                    
                            cursor.execute(sql_exists,(buyer, each_order, item_code, Color, Cp_Type, activity))
                            data = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                            
                            # --------------------------- [ Get Cp_Id for Updation ] ---------------------------
                            CP_Id = [row['CP_Id'] for row in data][0]
                        
                            for j in range(int(activities)):
                                print('each_order : ', each_order)
                                process = request.POST.get(f'process_{i}_{j}')
                                # process = process.strip() if process else None
                                complete_on = request.POST.get(f'complete_on_{i}_{j}') or None
                                detail = request.POST.get(f'details_{i}_{j}') or None
                                remark = request.POST.get(f'remark_{i}_{j}')
                                status = request.POST.get(f'status_{i}_{j}') or 1
                                file = request.FILES.get(f'file_{i}_{j}')
                                # file = 'jdd/'+ file
                                
                                # Check if file is uploaded
                                if file:
                                    # Save the file and get the file path
                                    file_name = fs.save(file.name, file)  # Save the file in the confirm_mail folder
                                    file_path = fs.url(file_name)  # Get the relative URL of the saved file
                                else:
                                    file_path = None  # If no file is uploaded, set file_path to None

                                # Execute the stored procedure using SQL syntax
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
                                    CP_Id, style, each_order, item_code, process, Cp_Type, Color, activity,
                                    detail, complete_on, fab_type, entry_by, file_path, Updated_By, status
                                ])       
                                                
                                if remark:
                                    
                                    # Fetch CP_Dt_Id
                                    fetch_dt_id = f""" select Id from Internal_CP_Dt where Item_Code = '{item_code}' and process = '{process}' and CP_Id = '{CP_Id}'  """
                                    cursor.execute(fetch_dt_id)
                                    res = [{cursor.description[i][0] : value for i,value in enumerate(row)} for row in cursor.fetchall()]
                                    CP_Dt_Id = [row['Id'] for row in res][0]
                                    
                                    # Fetch existing remarks
                                    saved_remarks = """ select Remark from Internal_CP_Remark where CP_Id = %s and CP_Dt_Id = %s """
                                    cursor.execute(saved_remarks,(CP_Id,CP_Dt_Id))
                                    fetch_remarks = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                                    
                                    # Check if the remark already exists
                                    existing_remarks = [row['Remark'] for row in fetch_remarks]
                                    
                                    if remark in existing_remarks:
                                        print("Remark already exists, skipping insertion.")
                                    else:                                
                                        # Insert new remark
                                        sql_remark = """ insert into Internal_CP_Remark(CP_Id,CP_Dt_Id,Remark,Entry_By,Entry_On) values(%s,%s,%s,%s,%s) """
                                        cursor.execute(sql_remark,(CP_Id,CP_Dt_Id,remark,entry_by,entry_on))  
                                
        messages.success(request,'Data Has Been Saved Successfully')        
        
        return redirect("InternalCPPage")