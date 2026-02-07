from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, connections
from Database.models import *
from django.db.models import F
from django.http import JsonResponse
from datetime import datetime, date
from django.contrib import messages

class GenerateRequirementView(View):
    def get(self,request):
        
        entry_by = request.session.get('userid')
        
        unit_dropdown = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit",user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        
        with connections['ORACLE'].cursor() as cursor:
            
            oracle = """ select Item_Group as Id, Item_Group from ItemGroup_Mt Where Active = 'A' order by Item_Group  """
            cursor.execute(oracle)
            itemGrp_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if fetch:= request.GET.get('fetch'):
                if fetch == 'Item_SubGroup':
                    item_grp = request.GET.get('item_grp')
                    
                    oracle_1 = """ select Item_SubGroup from ItemSubGroup_Mt where Active='A' and Item_Group = %s order by Item_SubGroup """
                    cursor.execute(oracle_1,(item_grp,))
                    itemSubGrp_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                    context = { 'Item_SubGroup': itemSubGrp_dropdown }
                    return JsonResponse(context, safe=False)
                
                elif fetch == 'ItemCode':
                    item_grp = request.GET.get('item_grp')
                    item_sub_group = request.GET.get('item_sub_group')

                    if item_grp and item_sub_group:
                        
                        oracle_2 = """ select Item_Code from Item_Mt where Item_Group = %s and Item_SubGroup = %s and Active = 'A' order by Item_Code """
                        cursor.execute(oracle_2,(item_grp, item_sub_group))
                        itemCode_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = { 'Item_Code': itemCode_dropdown }
                        return JsonResponse(context,safe=False)                        
                
            cursor.close()
            
        
        with connection.cursor() as cursor:
            
            sql = """ select R.Req_Type_Code, R.Req_Name from GlobalPermissions G
                        join PermissionList P on G.Menu_Code = P.Menu_Code and P.Perm_Code = G.Perm_Code
                        join Requirement_Type R on P.Perm_Name = R.Req_Name
                        where G.Deleted = 0 and  P.Deleted = 0 and P.Active = 1 and G.User_Id = %s """
            cursor.execute(sql,(entry_by,))
            requirement_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_table':
                    unit = request.GET.get('unit')
                    req_type = request.GET.get('req_type')
                    
                    if unit and req_type:
                        
                        fetch = """ select MenuCode, Seq_No, Header_Name, Field_Type, Is_Mandatory,Field_Value from Dynamic_Table_Mt where 
                                        Mapped_For = %s and Active = 1 order by Seq_No """
                        cursor.execute(fetch,(req_type,))
                        table_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]

                        # get = """ select Mc_Type_Code, Machine_Type from Machine_Type where Active = 1 order by Machine_Type """
                        # cursor.execute(get)
                        get = """ select Distinct T.Mc_Type_Code, T.Machine_Type from Machine_Mt Mt
                                    join Machine_Type T on Mt.Mc_Type_Code = T.Mc_Type_Code 
                                    where Mt.Unit_Code = %s and Mt.Active = 1 and T.Active = 1 """
                        cursor.execute(get,(unit,))
                        
                        machinetype_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        department = """ select Dept_Code, Dept_Name from Department where Active = 1 order by Dept_Name """
                        cursor.execute(department)
                        department_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        
                        uom = """ select Id, UOM from UOM where Active = 1 order by UOM """
                        cursor.execute(uom)
                        UOM_dropdown = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        formatted_table = []
                        for row in table_data:
                            
                            if row['Field_Type'] == 'dropdown':
                                
                                if row['Header_Name'] == 'Machine Type':
                                    formatted_table.append({
                                        'MenuCode': row['MenuCode'],
                                        'Seq_No': row['Seq_No'],
                                        'Header_Name': row['Header_Name'],
                                        'Field_Type': row['Field_Type'],
                                        'Is_Mandatory': row['Is_Mandatory'],
                                        'Field_Value': machinetype_dropdown,
                                    })
                                    
                                elif row['Header_Name'] == 'Department From' or row['Header_Name'] == 'Department To':
                                    
                                    formatted_table.append({
                                        'MenuCode': row['MenuCode'],
                                        'Seq_No': row['Seq_No'],
                                        'Header_Name': row['Header_Name'],
                                        'Field_Type': row['Field_Type'],
                                        'Is_Mandatory': row['Is_Mandatory'],
                                        'Field_Value': department_dropdown,
                                    })
                                
                                elif row['Header_Name'] == 'UOM':

                                    formatted_table.append({
                                        'MenuCode': row['MenuCode'],
                                        'Seq_No': row['Seq_No'],
                                        'Header_Name': row['Header_Name'],
                                        'Field_Type': row['Field_Type'],
                                        'Is_Mandatory': row['Is_Mandatory'],
                                        'Field_Value': UOM_dropdown,
                                    })
                                    
                                elif row['Header_Name'] == 'Item Group':
                                    formatted_table.append({
                                        'MenuCode': row['MenuCode'],
                                        'Seq_No': row['Seq_No'],
                                        'Header_Name': row['Header_Name'],
                                        'Field_Type': row['Field_Type'],
                                        'Is_Mandatory': row['Is_Mandatory'],
                                        'Field_Value': itemGrp_dropdown,
                                    })

                                else:
                                    formatted_table.append({
                                        'MenuCode': row['MenuCode'],
                                        'Seq_No': row['Seq_No'],
                                        'Header_Name': row['Header_Name'],
                                        'Field_Type': row['Field_Type'],
                                        'Is_Mandatory': row['Is_Mandatory'],
                                        'Field_Value': '',
                                    })
                            else:
                                formatted_table.append({
                                    'MenuCode': row['MenuCode'],
                                    'Seq_No': row['Seq_No'],
                                    'Header_Name': row['Header_Name'],
                                    'Field_Type': row['Field_Type'],
                                    'Is_Mandatory': row['Is_Mandatory'],
                                    'Field_Value': None,
                                })       
                        context = { 'table_data' : formatted_table }
                                
                        return JsonResponse(context, safe=False)
                    
                elif call == 'get_machineNo':
                    machine_type = request.GET.get('machine_type')
                    
                    if machine_type:
                        
                        fetch_1 = """ select Machine_No from Machine_Mt where Mc_Type_Code = %s """
                        cursor.execute(fetch_1,(machine_type,))
                        dropdown_machineNo = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        fetch_2 = """ select Mc_Parts_Code,Parts_Name from Machine_Parts where Mc_Type_Code = %s and Active = 1 order by Parts_Name """
                        cursor.execute(fetch_2,(machine_type,))
                        dropdown_parts = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = { 'machine_no': dropdown_machineNo, 'parts_detail': dropdown_parts }
                        
                        return JsonResponse(context,safe=False)
                    
                elif call == 'last_dtls':
                    
                    unit_code = request.GET.get('unit_code')
                    req_type = request.GET.get('req_type')
                    req_item = request.GET.get('req_item')
                    check_for = request.GET.get('check_for')
                    
                    if check_for == 'Machine_Parts':
                        last_req = """ select top 1 CAST(D.Entry_On as Date) as Entry_Date, D.Quantity from Machine_Requirement_Mt M
                                            join Machine_Requirement_Dt D on M.Req_Type_Code = D.Req_Type_Code
                                            where M.Unit_Code = %s and M.Req_Type_Code = %s and D.Mc_Parts_Code = %s 
                                            order by D.Entry_On desc """
                    
                    elif check_for == 'Others':
                        last_req = """ select CAST(D.Entry_On as Date) as Entry_Date, D.Quantity from Machine_Requirement_Mt M
                                            join Machine_Requirement_Dt D on M.Req_Type_Code = D.Req_Type_Code
                                            where M.Unit_Code = %s and M.Req_Type_Code = %s and D.Item_Code = %s 
                                            order by D.Entry_On desc """
                                            
                    cursor.execute(last_req,(unit_code, req_type, req_item))
                    # row = cursor.fetchone()
                    # if row is not None:
                    #     last_data = {cursor.description[i][0]: value for i, value in enumerate(row)}
                    # else:
                    #     last_data = None
                    last_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                        
                    return JsonResponse(last_data, safe=False)   

        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'requirement_dropdown': requirement_dropdown,
            'unit_dropdown': unit_dropdown,
        }
        
        return render(request,'generate_requirement.html',context)
    
    def post(self, request):
        
        unit_code = request.POST.get('unit_code')
        requirement_type = int(request.POST.get('requirement_type'))
        Requirement_Code = request.POST.get('Requirement_Code')
        count = int(request.POST.get('row_count'))
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        current_date = date.today().strftime('%Y%m%d')
        
        is_saved = False
        
        if unit_code and requirement_type:
            
            with connection.cursor() as cursor:
                
                last_code = """ SELECT 
                                COALESCE(MAX(CAST(RIGHT(Requirement_Code, CHARINDEX('/', REVERSE(Requirement_Code)) - 1) AS INT)), 0) + 1 AS NextNumber
                            FROM 
                                Machine_Requirement_Mt """
                cursor.execute(last_code)
                code_id = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                code_id = [row['NextNumber'] for row in code_id][0]
                
                if requirement_type == 1:
                    Requirement_Code = f'REQ/MP/{code_id}'
                
                elif requirement_type == 2:
                    Requirement_Code = f'REQ/OTH/{code_id}'
                    
                elif requirement_type == 3:
                    Requirement_Code = f'REQ/IR/{code_id}'
                    
                # try:
                    
                insert_Mt = """ insert into Machine_Requirement_Mt(Requirement_Code, Unit_Code, Req_Type_Code, Entry_By, Entry_On) 
                            Values(%s, %s, %s, %s, %s) """  

                cursor.execute(insert_Mt, (Requirement_Code, unit_code, requirement_type, entry_by, entry_on))
            
            
                for i in range(count + 1):
                        
                    machine_type = request.POST.get(f'machine_type_{i}')
                    machine_number = request.POST.get(f'machine_number_{i}')
                    machine_part = request.POST.get(f'machine_parts_name_{i}')
                    uom = request.POST.get(f'uom_{i}')
                    quantity = request.POST.get(f'quantity_{i}')
                    parts_rate = request.POST.get(f'parts_rate_{i}')
                    remarks = request.POST.get(f'remarks_{i}')
                    
                    last_requirement_date = request.POST.get(f'last_requirement_date_{i}') or None
                    last_requirement_quantity = request.POST.get(f'last_requirement_quantity_{i}')
                    
                    department_from = request.POST.get(f'department_from_{i}')
                    department_to = request.POST.get(f'department_to_{i}')
                    requirement = request.POST.get(f'requirement_{i}')
                    
                    item_group = request.POST.get(f'item_group_{i}')
                    item_sub_group = request.POST.get(f'item_sub_group_{i}')
                    item_code = request.POST.get(f'item_code_{i}')
                    rate = request.POST.get(f'rate_{i}')
                    
                    
                    if machine_type and machine_number and machine_part:
                    
                        insert_dt = """ insert into Machine_Requirement_Dt(Requirement_Code, Req_Type_Code, Mc_Type_Code, Machine_No, Mc_Parts_Code, UOM_Id, Quantity, 
                                            Parts_Rate, Remarks, Last_Requirement_Date, Last_Requirement_Qty, Entry_by, Entry_On)
                                            values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)  """
                                            
                        cursor.execute(insert_dt,(Requirement_Code, requirement_type, machine_type, machine_number, machine_part, uom, quantity, parts_rate, remarks, 
                                                    last_requirement_date, last_requirement_quantity, entry_by, entry_on))
                    
                        is_saved = True
                        
                    elif department_from and department_to and requirement:
                            
                        insert_dt_2 = """ insert into Machine_Requirement_Dt(Requirement_Code, Req_Type_Code, Department_From, Department_To, Requirement, Remarks, 
                                            Entry_By, Entry_On) values(%s, %s, %s, %s, %s, %s, %s, %s) """
                                            
                        cursor.execute(insert_dt_2,(Requirement_Code, requirement_type, department_from, department_to, requirement, remarks, entry_by, entry_on))
                        
                        is_saved = True
                        
                    
                    elif item_group and item_sub_group and item_code:
                            
                        insert_dt_3 = """ insert into Machine_Requirement_Dt(Requirement_Code, Req_Type_Code, Item_Group, Item_Sub_Group, Item_Code, UOM_Id, Quantity, 
                                                Remarks, Parts_Rate, Last_Requirement_Date, Last_Requirement_Qty, Entry_By, Entry_On)
                                                values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                                
                        cursor.execute(insert_dt_3,(Requirement_Code, requirement_type, item_group, item_sub_group, item_code, uom, quantity, remarks, rate, 
                                                        last_requirement_date, last_requirement_quantity, entry_by, entry_on))
                        
                        is_saved = True

            cursor.close()
                
            if is_saved:
                messages.success(request,'Data Has been Saved Successfully')    
        
        return redirect('GenerateRequiremntPage')