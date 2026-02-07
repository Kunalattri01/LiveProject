from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages
from Database.models import *
from django.db.models import F

class MachineRegistrationView(View):
    def get(self,request):
        
        search_indices = list(range(11))
        
        machine_code = request.GET.get('machine_code')
        
        unit_data = GlobalPermissions.objects.filter(perm_type = 'Unit', user_id = request.session.get('userid'), deleted = 0).values(UnitCode = F('unit_code__unit_code'),UnitName = F('unit_code__unit_name')).order_by('UnitName')
        
        with connection.cursor() as cursor:
            
            sql = """ select Mc_Type_Code , Machine_Type from Machine_Type where Active = 1 order by Machine_Type """
            cursor.execute(sql)
            drp_machine_type = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_1 = """ select Mc_Model_Code, Model_Name from Machine_Model where Active = 1 order by Model_Name """
            cursor.execute(sql_1)
            drp_machine_model = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql_2 = """ select Mc_Brand_Code, Brand_Name from Machine_Brand where Active = 1 order by Brand_Name """
            cursor.execute(sql_2)
            drp_machine_brand = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            get = """ select m.Machine_Code, m.Mc_Serial_No, m.Machine_No, u.Unit_Name, t.Machine_Type, md.Model_Name, b.Brand_Name, 
                            m.Service_Days, m.Service_Date, m.Active,
                            CASE 
                                WHEN m.Status = 'S' THEN 'Sold'
                                WHEN m.Status = 'I' THEN 'In-Active'
                                WHEN m.Status = 'A' THEN 'Active'
                            END as Status
                        from Machine_Mt m
                            join Unit u on m.Unit_Code = u.Unit_Code
                            join Machine_Type t on m.Mc_Type_Code = t.Mc_Type_Code
                            join Machine_Model md on m.Mc_Model_Code = md.Mc_Model_Code
                            join Machine_Brand b on m.Mc_Brand_Code = b.Mc_Brand_Code """
                            
            cursor.execute(get)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            get_1 = """ select * from Machine_Mt where Machine_Code = %s """
            cursor.execute(get_1,(machine_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            cursor.close()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "dropdown_unit": unit_data,
            'drp_machine_type': drp_machine_type,
            'drp_machine_model': drp_machine_model,
            'drp_machine_brand': drp_machine_brand,
            # "dropdown_data": dropdown_data,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'machine_details/machine_registration.html',context)
    
    def post(self,request):
        
        machine_code = request.POST.get('machine_code')
        machine_no = request.POST.get('machine_no')
        
        unit = request.POST.get('unit')
        machine_type = request.POST.get('machine_type')
        machine_model = request.POST.get('machine_model')
        machine_brand = request.POST.get('machine_brand')
        
        serial_no = request.POST.get('serial_no')
        service_days = request.POST.get('service_days') or None
        service_date = request.POST.get('service_date') or None
        status = request.POST.get('status')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not (machine_code and machine_no):
                print('not')
                # ------------- Getting the Next Machine Code -------------
                fetch = """ SELECT 
                                'II/MC_' + CAST(
                                    ISNULL(MAX(CAST(SUBSTRING(Machine_Code, 7, LEN(Machine_Code)) AS INT)), 0) + 1 
                                    AS VARCHAR
                                ) AS Next_Machine_Code
                            FROM Machine_Mt """
                            
                cursor.execute(fetch)
                machine_code_tuple = cursor.fetchone()
                machine_code = machine_code_tuple[0]
                
                print('machine_code',machine_code)
                
                # -------------- Getting UnitName for Prefix In Machine No -----------------
                get_unit = """ select Unit_Name from Unit where Unit_Code = %s """
                cursor.execute(get_unit,(unit,))
                unit_name_list = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                get_prefix = """ select Prefix_Code from Machine_Type where Mc_Type_Code = %s """
                cursor.execute(get_prefix, (machine_type, ))
                prefix_list = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                unit_name = [row['Unit_Name'] for row in unit_name_list][0]
                pre = [row['Prefix_Code'] for row in prefix_list][0]
                prefix = f'{pre}/{unit_name}/'
                      
                print('prefix',prefix)   
                
                # ------------- Getting Next Machine No for the Specific Unit ---------------
                fetch_1 = f""" DECLARE @prefix VARCHAR(50) = '{prefix}'

                                SELECT 
                                    @prefix + CAST(
                                        ISNULL(MAX(CAST(SUBSTRING(MACHINE_NO, LEN(@prefix) + 1, LEN(MACHINE_NO)) AS INT)), 0) + 1
                                        AS VARCHAR
                                    ) AS Next_Mach_No
                                FROM Machine_Mt
                                WHERE MACHINE_NO LIKE @prefix + '%' """
                                
                cursor.execute(fetch_1)
                machine_no_tuple = cursor.fetchone()
                
                machine_no = machine_no_tuple[0]
                print('machine_no',machine_no)
                # -------------- Inserting Data in the Table --------------
                insert = """ insert into Machine_Mt(Machine_Code, Machine_No, Unit_Code, Mc_Type_Code, Mc_Model_Code, Mc_Brand_Code, Mc_Serial_No, Service_Days, 
                                Service_Date, Status, Active) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)  """
                                
                cursor.execute(insert,(machine_code, machine_no, unit, machine_type, machine_model, machine_brand, serial_no, service_days, service_date, status, active))
                messages.success(request,'Data Has Been Saved Succesfully')
                
            else:
                
                update = """ update Machine_Mt Set Unit_Code = %s, Mc_Type_Code = %s, Mc_Model_Code = %s, Mc_Brand_Code = %s, Service_Days = %s, Mc_Serial_No = %s,
                                Service_Date = %s, Status = %s, Active = %s where Machine_Code = %s and Machine_No = %s """
                
                cursor.execute(update,(unit, machine_type, machine_model, machine_brand, service_days, serial_no, service_date, status, active, machine_code, machine_no))
                messages.warning(request,'Data Has Been Updated Succesfully')
                
        return redirect('MachineRegistrationPage')