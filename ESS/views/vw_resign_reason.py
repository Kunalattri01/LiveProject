from django.views import View
from django.shortcuts import render,redirect
from django.db import connection
from dateutil.relativedelta import relativedelta
from datetime import datetime, timedelta
from django.contrib import messages
from UserInterface.utils import Export_Excel
from django.http import HttpResponse, JsonResponse
from Database.models import *
from django.db.models import F

class ResignReasonView(View):
    def get(self,request):
        
        unit_code = request.GET.get('unit')
        from_date =  request.GET.get('from_date') or datetime.now().date() - timedelta(30)
        to_date =  request.GET.get('to_date') or datetime.now().date()
        
        unit_dropdown = GlobalPermissions.objects.filter(deleted = False,perm_type = "Unit",user_id = request.session.get('userid')).values("unit_code",unit_name=F('unit_code__unit_name')).order_by('unit_code__unit_name')
        
        thead = [ '#', 'E_CODE', 'P_CODE', 'GENDER', 'NAME', 'DEPT', 'DESG', 'UNIT', 'JOINING DATE', 'RESIGN DATE', 'WORK DURATION',
                    'PHONE', 'AADHAR NO', 'REASON', 'COMMENT']
        data = []
        data1 = []
        with connection.cursor() as cursor:
            
            # unit = """ select distinct payroll_unit_name from FINANCIALYEAR where ACTIVE = 1 """
            # cursor.execute(unit)
            # unit_dropdown =  [{cursor.description[i][0]: value for i, value in enumerate(row)}for row in cursor.fetchall()]
            
            if unit_code:
                
                # ---------------- Staff Data -----------------------
                sql = """ EXEC ResignReasonDisplay @Flag = %s, @from_date = %s,  @to_date = %s; """
                cursor.execute(sql,['STAFF', from_date, to_date])
                data = [{cursor.description[i][0]: value.strip() if isinstance(value, str) else value for i, value in enumerate(row)} for row in cursor.fetchall()]            
                
                # ---------------- Worker Data -----------------------
                sql_1 = """ EXEC ResignReasonDisplay @Flag = %s, @from_date = %s,  @to_date = %s; """
                cursor.execute(sql_1, ['WORKER', from_date, to_date])
                data1 = [{cursor.description[i][0]: value.strip() if isinstance(value, str) else value for i, value in enumerate(row)} for row in cursor.fetchall()]            
            
            cursor.close()
            
            
        staff_data = []
        worker_data = []
        
        # Staff Data
        if data:
            for row in data:
                if row['UnitName'].strip() == unit_code:
                    
                    join_obj = row['doj']
                    resign_obj = row['r_date']
                    
                    if isinstance(row['doj'], str):
                        join_obj = datetime.strptime(row['doj'], '%Y-%m-%d').date()
                        
                    if isinstance(row['r_date'], str):
                        resign_obj = datetime.strptime(row['r_date'], '%Y-%m-%d').date()
                    
                    diff = relativedelta(resign_obj, join_obj)
                    
                    working_duration = f"{diff.years} Yr(s), {diff.months} month(s), {diff.days} day(s)"
                    
                    row['Work_Duration'] = working_duration
                    row['doj'] = join_obj
                    row['r_date'] = resign_obj
                
                    staff_data.append(row)
        
        # Worker Data           
        if data1:                    
            for val in data1:
                if val['UnitName'].strip() == unit_code:
                    
                    join_obj = val['doj']
                    resign_obj = val['r_date']
                    
                    if isinstance(val['doj'], str):
                        join_obj = datetime.strptime(val['doj'], '%Y-%m-%d').date()
                        
                    if isinstance(val['r_date'], str):
                        resign_obj = datetime.strptime(val['r_date'], '%Y-%m-%d').date()
                        
                    diff = relativedelta(resign_obj, join_obj)
                    
                    working_duration = f"{diff.years} Yr(s), {diff.months} month(s), {diff.days} day(s)"
                    
                    val['Work_Duration'] = working_duration
                    val['doj'] = join_obj
                    val['r_date'] = resign_obj
                    
                    worker_data.append(val)
                    
        if call := request.GET.get('call'):
            
            if call == 'get_excel':
                download_tb = request.GET.get('type')
                
                try:       
                    
                    headers = thead
                    
                    datas = [[ id + 1, row['EMP_CODE'], row['pay_code'], row['gender'], row['name'], row['dept_name'], 
                                row['desg_name'], row['UNIT_NAME'], row['doj'].strftime('%d-%b-%y'), 
                                row['r_date'].strftime('%d-%b-%y'), row['Work_Duration'], row['phone'], row['ADHAR_NO'], 
                                row['reason'], row['Comment']  ] for id , row in enumerate(staff_data if download_tb == 'StaffData' else worker_data)]
                        
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, headers)
                    excel_buffer.seek(0)

                    response = HttpResponse(
                        excel_buffer.getvalue(),
                        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                    )
                    response['Content-Disposition'] = 'attachment; filename="design_report.xlsx"'
                    return response

                except Exception as e:
                    return JsonResponse({"error": str(e)})
    
        context = {
            'base_rights': request.base_rights,
            "table_report": True,
            "secondary_report": True,
            'thead' : thead,
            'staff_data' : staff_data,
            'worker_data' : worker_data,
            'unit_dropdown' : unit_dropdown,
            'from_date' : from_date,
            'to_date' : to_date,
            'today_date': datetime.now().strftime('%d-%b-%y')
        }
        
        return render(request, 'resign_reason.html', context)
    
    def post(self, request):
        
        count = 4000
        category_count = 2
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        saved_flag = False
        
        with connection.cursor() as cursor:
            
            for i in range(category_count):
                for j in range(count):
                    
                    emp_code = request.POST.get(f'emp_code_{i}_{j}')
                    pay_code = request.POST.get(f'pay_code_{i}_{j}')
                    unit_code = request.POST.get(f'unit_code_{i}_{j}')
                    sub_code = request.POST.get(f'sub_code_{i}_{j}')
                    doj = request.POST.get(f'doj_{i}_{j}')
                    r_date = request.POST.get(f'r_date_{i}_{j}')
                    phone = request.POST.get(f'phone_{i}_{j}')
                    aadhar = request.POST.get(f'aadhar_{i}_{j}')
                    
                    category = request.POST.get(f'resg_cat_{i}_{j}')
                    comment = request.POST.get(f'resign_cmt_{i}_{j}')
                    
                    if category and comment:
                        insert = """ insert into Resign_Reason(Emp_Code, Pay_Code, Unit_Code, Sub_Code, DOJ, DOL, Mobile_No, 
                                    AADHAR_No, Comment, Category, Entry_By, Entry_On) Values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                        
                        cursor.execute(insert, (emp_code, pay_code, unit_code, sub_code, doj, r_date, phone, aadhar, comment, 
                                                    category, entry_by, entry_on))
                        
                        saved_flag = True
                        
            cursor.close()
            
        if saved_flag:
            messages.success(request, 'Data has been saved Successfully')

        return redirect(request.get_full_path())