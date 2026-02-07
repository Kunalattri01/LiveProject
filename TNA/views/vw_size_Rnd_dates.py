from django.views import View
from django.shortcuts import render, redirect
from datetime import datetime
from Database.models import *
from django.db.models import F
from django.db import connection, connections
from collections import defaultdict

class SizeSetRndView(View):
    def get(self, request):
        
        today = datetime.today()
        UserId = request.session.get('userid')
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime(start_year, 4, 1).date()
        to_date = request.GET.get('to_date') or datetime.now().date()
        buyer_code = request.GET.get('buyer_code') or ''
        unit_code = request.GET.get('unit_code')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        buyer_code_list = tuple(row['apps_buyer_code'] for row in dropdown_buyer)
        buyer_code_str = ', '.join(f"'{b}'" for b in buyer_code_list)
            
        dropdown_unit = GlobalPermissions.objects.filter(deleted = False, perm_type = "Unit", 
                            user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
            
        with connection.cursor() as cursor:
            
            sql_handover = f""" Select TRIM(P.Buyer_Name) as Buyer_Code, P.Style_No, P.Order_No, MIN(P.File_Handover_Date) as File_Handover_Date, 
                                    P.Planning_Unit, U.Unit_Name
                                    from PPC_ALLOCATE P
									JOIN Unit U on P.Planning_Unit = U.Unit_Code
                                    where P.File_Handover_Date is not null and P.Planning_Unit is not null 
                                    and P.Planning_Unit = '{unit_code}' and
                                    (
                                        ('{buyer_code}' IS NOT NULL AND '{buyer_code}' <> '' AND P.Buyer_Name = '{buyer_code}')
                                        OR ('{buyer_code}' IS NULL OR '{buyer_code}' = '' AND P.Buyer_Name IN ({buyer_code_str}))
                                    )
                                    and P.Plan_Delivery_Date is not null
                                    Group by P.Planning_Unit, P.Buyer_Name, P.Style_No, P.Order_No, U.Unit_Name
                                    Order by P.Style_No, P.Order_No """
                                    
            cursor.execute(sql_handover)
            handover_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if handover_data:
                
                order_no_list = tuple(row['Order_No'] for row in handover_data)
                order_no_str = ', '.join(f"'{o}'" for o in order_no_list)
                
                sql_saved = f""" Select Mt.RND_SZ_Id, Mt.Buyer_Code, Mt.Style_No, Mt.Order_No, 
                                    Dt.Title, Dt.Plan_Date, Dt.Actual_Date, Dt.Approve_Status, Dt.Approval_Date, Dt.Factory_Remark, 
                                    Dt.Merchant_Remark
                                    from RND_SZ_Approval_Mt Mt
                                    JOIN RND_SZ_Approval_Dt Dt ON Mt.RND_SZ_Id = Dt.RND_SZ_Id
                                    where Order_No IN ({order_no_str}) """
                                    
                cursor.execute(sql_saved)
                saved_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
            rights = """ select P.Perm_Code, P.Perm_Name  from GlobalPermissions G
                Join PermissionList P on G.Menu_Code = P.Menu_Code and G.Perm_Code = P.Perm_Code 
                and G.Perm_Type = 'Other' and P.Active = 1 and P.Deleted = 0
                where G.Menu_Code = 'MU0155' and G.Deleted = 0 and G.User_Id = %s """
                
            cursor.execute(rights, (UserId,))
            rights_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        with connections['ORACLE'].cursor() as cursor:
            
            if handover_data:
                
                sql_dtl = f""" Select TRIM(O.BUYER_CODE) AS BUYER_CODE, O.STYLE_NO, O.ORDER_NO, O.ORDER_DATE, B.BUYER_NAME
                                from Order_St_Mt O 
                                JOIN BUYER_MT B ON O.BUYER_CODE = B.BUYER_CODE
                                where O.ORDER_NO IN ({order_no_str}) and Shipped_Status = 'I' """
                                
                cursor.execute(sql_dtl)
                report_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
     
        result_dict = {}
        
        if handover_data:
            
            for row in report_data:
                
                for item in handover_data:
                    
                    if row['BUYER_CODE'] == item['Buyer_Code'] and row['STYLE_NO'] == item['Style_No'] and row['ORDER_NO'] == item['Order_No']:
                        
                        row['Unit_Name'] = item['Unit_Name']
                    
                
                for val in saved_data:
                    if ( 
                        row['BUYER_CODE'] == val['Buyer_Code'] 
                        and row['STYLE_NO'] == val['Style_No'] 
                        and row['ORDER_NO'] == val['Order_No']
                    ):
                        if val['Title'] == 'Size Set':
                            row['Sz_title'] = 'Size Set'
                            row['Sz_plan_dt'] = val['Plan_Date']
                            row['Sz_actual_dt'] = val['Actual_Date']
                            row['Sz_aprv_status'] = val['Approve_Status']
                            row['Sz_aprv_dt'] = val['Approval_Date']
                            row['Sz_fact_rmk'] = val['Factory_Remark']
                            row['Sz_merc_rmk'] = val['Merchant_Remark']
                        
                        elif val['Title'] == 'R&D (2 Pcs)':
                            row['Rnd_title'] = 'R&D (2 Pcs)'
                            row['Rnd_plan_dt'] = val['Plan_Date']
                            row['Rnd_actual_dt'] = val['Actual_Date']
                            row['Rnd_aprv_status'] = val['Approve_Status']
                            row['Rnd_aprv_dt'] = val['Approval_Date']
                            row['Rnd_fact_rmk'] = val['Factory_Remark']
                            row['Rnd_merc_rmk'] = val['Merchant_Remark']
                        
                outer_key = row['Unit_Name']    
                middle_key = row['BUYER_NAME']    
                inner_key = f"{row['STYLE_NO']} | {row['ORDER_NO']}"
                
                if outer_key not in result_dict:
                    result_dict[outer_key] = {}
                    
                if middle_key not in result_dict[outer_key]:
                    result_dict[outer_key][middle_key] = {}

                    
                    
                if inner_key not in result_dict[outer_key][middle_key]:
                    result_dict[outer_key][middle_key][inner_key] = [{
                        'title' : 'Size Set',
                        'BUYER_CODE' : row['BUYER_CODE'],
                        'STYLE_NO' : row['STYLE_NO'],
                        'ORDER_NO' : row['ORDER_NO'],
                        'plan_date' : row.get('Sz_plan_dt') or None,
                        'actual_date' : row.get('Sz_actual_dt') or None,
                        'is_approved' : row.get('Sz_aprv_status') or '',
                        'approved_date' : row.get('Sz_aprv_dt') or None,
                        'factory_remark' : row.get('Sz_fact_rmk') or '',
                        'merchant_remark' : row.get('Sz_merc_rmk') or '',
                    }]
                    
                result_dict[outer_key][middle_key][inner_key].append({
                    'title' : 'R&D (2 Pcs)',
                    'BUYER_CODE' : row['BUYER_CODE'],
                    'STYLE_NO' : row['STYLE_NO'],
                    'ORDER_NO' : row['ORDER_NO'],
                    'plan_date' : row.get('Rnd_plan_dt') or None,
                    'actual_date' : row.get('Rnd_actual_dt') or None,
                    'is_approved' : row.get('Rnd_aprv_status') or '',
                    'approved_date' : row.get('Rnd_aprv_dt') or None,
                    'factory_remark' : row.get('Rnd_fact_rmk') or '',
                    'merchant_remark' : row.get('Rnd_merc_rmk') or '',
                })
                
        # print('result_dict :', result_dict)
                
        context = {
            'base_rights': request.base_rights,
            'main_buttons': True,
            'first_report': True,
            'from_date': from_date,
            'to_date': to_date,
            'current_date': today.date(),
            'dropdown_buyer': dropdown_buyer,
            'buyer_code': buyer_code,
            'result_dict': result_dict,
            'rights_data': rights_data,
            'dropdown_unit': dropdown_unit,
        }
        
        return render(request, 'size_Rnd_dates.html', context)
    
    def post(self, request):
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        unit_count = request.POST.get('unit_count')
        # buyer_code = request.GET.get('buyer_code')
        
        # print('buyer_code : ', buyer_code)
        print('unit_count : ', unit_count)

        with connection.cursor() as cursor:
            
            for i in range(int(unit_count)):
                
                buyer_count = request.POST.get(f'buyer_count_{i+1}')
                print('buyer_count : ', buyer_count)
                                
                for j in range(int(buyer_count)):
                    
                    Style_Count = request.POST.get(f'style_count_{i+1}_{j+1}')
                    
                    print('Style_Count : ', Style_Count)
                    
                    for k in range(int(Style_Count)):
                        
                        buyer_code = request.POST.get(f'Buyer_Code_{i+1}_{j+1}_{k+1}')
                        Style_No = request.POST.get(f'Style_No_{i+1}_{j+1}_{k+1}')
                        Order_No = request.POST.get(f'Order_No_{i+1}_{j+1}_{k+1}')
                        
                        print('buyer_code : ', buyer_code)
                        print('Style_No : ', Style_No)
                        print('Order_No : ', Order_No)
                        
                        for l in range(2):
                        
                            title = request.POST.get(f'title_{i+1}_{j+1}_{k+1}_{l+1}')
                            plan_date = request.POST.get(f'plan_dt_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            actual_date = request.POST.get(f'actual_dt_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            approve_status = request.POST.get(f'is_approved_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            approval_date = request.POST.get(f'approve_dt_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            factory_remark = request.POST.get(f'fact_rmk_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            merchant_remark = request.POST.get(f'merc_rmk_{i+1}_{j+1}_{k+1}_{l+1}') or None
                            
                            if title and (plan_date or actual_date or approve_status or approval_date or factory_remark or merchant_remark):
                            
                                fetch_id = """ Select ISNULL(MAX(RND_SZ_Id) + 1, 1) AS RND_SZ_Id from RND_SZ_Approval_Mt """
                                cursor.execute(fetch_id)
                                
                                rnd_sz_id = cursor.fetchone()[0]

                                sql_insert_mt = """
                                    IF NOT EXISTS (
                                        SELECT 1 
                                        FROM RND_SZ_Approval_Mt 
                                        WHERE Buyer_Code = %s AND Style_No = %s AND Order_No = %s
                                    )
                                    BEGIN
                                        INSERT INTO RND_SZ_Approval_Mt (RND_SZ_Id, Buyer_Code, Style_No, Order_No, Entry_On, Entry_By) 
                                        VALUES (%s, %s, %s, %s, %s, %s)
                                    END
                                    ELSE
                                    BEGIN
                                        SELECT RND_SZ_Id 
                                        FROM RND_SZ_Approval_Mt 
                                        WHERE Buyer_Code = %s AND Style_No = %s AND Order_No = %s
                                    END
                                """

                                params = (
                                    buyer_code, Style_No, Order_No,
                                    rnd_sz_id, buyer_code, Style_No, Order_No, entry_on, entry_by,
                                    buyer_code, Style_No, Order_No
                                )

                                cursor.execute(sql_insert_mt, params)
                            
                                # If you want to fetch the RND_SZ_Id after execution in the ELSE part:
                                try:
                                    result = cursor.fetchone()
                                    if result:
                                        rnd_sz_id = result[0]
                                    else:
                                        rnd_sz_id = rnd_sz_id
                                except Exception:
                                    rnd_sz_id = rnd_sz_id
                                    
                                    
                                sql_insert_dt = """ 
                                    IF NOT EXISTS (
                                            SELECT 1 
                                            FROM RND_SZ_Approval_Dt 
                                            WHERE RND_SZ_Id = %s AND Title = %s
                                        )
                                        BEGIN
                                            INSERT INTO RND_SZ_Approval_Dt (
                                                RND_SZ_Id, Title, Plan_Date, Actual_Date, Factory_Remark,
                                                Fact_Entry_On, Fact_Entry_By,
                                                Approval_Date, Approve_Status, Merchant_Remark,
                                                Merc_Entry_On, Merc_Entry_By
                                            )
                                            VALUES (
                                                %s, %s, %s, %s, %s,
                                                -- Factory audit only if relevant fields are filled
                                                CASE WHEN %s IS NOT NULL OR %s IS NOT NULL OR %s IS NOT NULL THEN %s ELSE NULL END,
                                                CASE WHEN %s IS NOT NULL OR %s IS NOT NULL OR %s IS NOT NULL THEN %s ELSE NULL END,
                                                %s, %s, %s,
                                                -- Merchant audit only if relevant fields are filled
                                                CASE WHEN %s IS NOT NULL OR %s IS NOT NULL OR %s IS NOT NULL THEN %s ELSE NULL END,
                                                CASE WHEN %s IS NOT NULL OR %s IS NOT NULL OR %s IS NOT NULL THEN %s ELSE NULL END
                                            )
                                        END
                                        ELSE
                                        BEGIN
                                            UPDATE RND_SZ_Approval_Dt
                                            SET
                                                Plan_Date = %s,
                                                Actual_Date = %s,
                                                Factory_Remark = %s,

                                                Fact_Entry_On = CASE 
                                                    WHEN Plan_Date <> %s OR Actual_Date <> %s OR Factory_Remark <> %s
                                                    OR (Plan_Date IS NULL AND %s IS NOT NULL) OR (Plan_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Actual_Date IS NULL AND %s IS NOT NULL) OR (Actual_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Factory_Remark IS NULL AND %s IS NOT NULL) OR (Factory_Remark IS NOT NULL AND %s IS NULL)
                                                    THEN %s ELSE Fact_Entry_On END,

                                                Fact_Entry_By = CASE 
                                                    WHEN Plan_Date <> %s OR Actual_Date <> %s OR Factory_Remark <> %s
                                                    OR (Plan_Date IS NULL AND %s IS NOT NULL) OR (Plan_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Actual_Date IS NULL AND %s IS NOT NULL) OR (Actual_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Factory_Remark IS NULL AND %s IS NOT NULL) OR (Factory_Remark IS NOT NULL AND %s IS NULL)
                                                    THEN %s ELSE Fact_Entry_By END,

                                                Approval_Date = %s,
                                                Approve_Status = %s,
                                                Merchant_Remark = %s,

                                                Merc_Entry_On = CASE 
                                                    WHEN Approve_Status <> %s OR Approval_Date <> %s OR Merchant_Remark <> %s
                                                    OR (Approve_Status IS NULL AND %s IS NOT NULL) OR (Approve_Status IS NOT NULL AND %s IS NULL)
                                                    OR (Approval_Date IS NULL AND %s IS NOT NULL) OR (Approval_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Merchant_Remark IS NULL AND %s IS NOT NULL) OR (Merchant_Remark IS NOT NULL AND %s IS NULL)
                                                    THEN %s ELSE Merc_Entry_On END,

                                                Merc_Entry_By = CASE 
                                                    WHEN Approve_Status <> %s OR Approval_Date <> %s OR Merchant_Remark <> %s
                                                    OR (Approve_Status IS NULL AND %s IS NOT NULL) OR (Approve_Status IS NOT NULL AND %s IS NULL)
                                                    OR (Approval_Date IS NULL AND %s IS NOT NULL) OR (Approval_Date IS NOT NULL AND %s IS NULL)
                                                    OR (Merchant_Remark IS NULL AND %s IS NOT NULL) OR (Merchant_Remark IS NOT NULL AND %s IS NULL)
                                                    THEN %s ELSE Merc_Entry_By END

                                            WHERE
                                                RND_SZ_Id = %s AND Title = %s
                                                AND (
                                                    Plan_Date <> %s OR Actual_Date <> %s OR Factory_Remark <> %s OR
                                                    Approval_Date <> %s OR Approve_Status <> %s OR Merchant_Remark <> %s OR
                                                    (Plan_Date IS NULL AND %s IS NOT NULL) OR (Plan_Date IS NOT NULL AND %s IS NULL) OR
                                                    (Actual_Date IS NULL AND %s IS NOT NULL) OR (Actual_Date IS NOT NULL AND %s IS NULL) OR
                                                    (Factory_Remark IS NULL AND %s IS NOT NULL) OR (Factory_Remark IS NOT NULL AND %s IS NULL) OR
                                                    (Approval_Date IS NULL AND %s IS NOT NULL) OR (Approval_Date IS NOT NULL AND %s IS NULL) OR
                                                    (Approve_Status IS NULL AND %s IS NOT NULL) OR (Approve_Status IS NOT NULL AND %s IS NULL) OR
                                                    (Merchant_Remark IS NULL AND %s IS NOT NULL) OR (Merchant_Remark IS NOT NULL AND %s IS NULL)
                                                )
                                        END

                                        """
                                    
                                params = (
                                    # Check if record exists
                                    rnd_sz_id, title,

                                    # --- INSERT values ---
                                    rnd_sz_id, title,
                                    plan_date, actual_date, factory_remark,

                                    # Factory entry condition (reused in case-when inside SQL)
                                    plan_date, actual_date, factory_remark, entry_on,
                                    plan_date, actual_date, factory_remark, entry_by,

                                    approval_date, approve_status, merchant_remark,
                                    approval_date, approve_status, merchant_remark, entry_on,
                                    approval_date, approve_status, merchant_remark, entry_by,

                                    # --- UPDATE values ---
                                    plan_date, actual_date, factory_remark,

                                    # Fact_Entry_On condition
                                    plan_date, actual_date, factory_remark,
                                    plan_date, plan_date,
                                    actual_date, actual_date,
                                    factory_remark, factory_remark,
                                    entry_on,

                                    # Fact_Entry_By condition
                                    plan_date, actual_date, factory_remark,
                                    plan_date, plan_date,
                                    actual_date, actual_date,
                                    factory_remark, factory_remark,
                                    entry_by,

                                    # Approval values
                                    approval_date, approve_status, merchant_remark,

                                    # Merc_Entry_On condition
                                    approve_status, approval_date, merchant_remark,
                                    approve_status, approve_status,
                                    approval_date, approval_date,
                                    merchant_remark, merchant_remark,
                                    entry_on,

                                    # Merc_Entry_By condition
                                    approve_status, approval_date, merchant_remark,
                                    approve_status, approve_status,
                                    approval_date, approval_date,
                                    merchant_remark, merchant_remark,
                                    entry_by,

                                    # --- WHERE clause comparison values ---
                                    rnd_sz_id, title,

                                    plan_date, actual_date, factory_remark,
                                    approval_date, approve_status, merchant_remark,

                                    plan_date, plan_date,
                                    actual_date, actual_date,
                                    factory_remark, factory_remark,

                                    approval_date, approval_date,
                                    approve_status, approve_status,
                                    merchant_remark, merchant_remark
                                )


                                
                                cursor.execute(sql_insert_dt, (params))
                        
        return redirect(request.get_full_path())