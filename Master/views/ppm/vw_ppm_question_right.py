from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages
from datetime import datetime
from django.http import JsonResponse

class PPM_QuesRightView(View):
    
    def get(self, request):
        
        with connection.cursor() as cursor:
            sql = """ select EmpCode, EmpName from EmployeeDetails where Active = 1 order by EmpName """
            cursor.execute(sql)
            emp_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    
                    emp_code = request.GET.get('emp_code')
                    responsible = request.GET.get('responsible')
                    
                    if emp_code and responsible:

                        # fetch = """ select Q.*, P.Process from PPM_QUESTION_MT Q
                        #                 Join PPM_PROCESS_MT P on P.Id = Q.Process_Id
                        #                 where Q.Active = 1 and Q.Responsible = %s Order by Q.Seq_No """
                        
                        fetch = """ select Q.*, P.Process,R.Active from PPM_QUESTION_MT Q
                                        Join PPM_PROCESS_MT P on P.Id = Q.Process_Id
										left join PPM_Ques_Right R On R.Ques_Id = Q.Ques_Id and R.EmpCode = %s
                                        where Q.Active = 1 and Q.Responsible = %s Order by Q.Seq_No """
                                        
                        cursor.execute(fetch,(emp_code, responsible))
                        ques_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        context = { 'ques_data' : ques_data }
                        
                        return JsonResponse(context, safe=False)
                        
                    
        
        context = {
            'base_rights' : request.base_rights,
            'show_input_block' : True,
            'emp_data' : emp_data,
        }
        
        return render(request, 'ppm/ppm_questions_right.html',context)
    
    
    def post(self, request):
        
        count = int(request.POST.get('count')) +  1
        emp_code = request.POST.get('emp_code')
        responsible = request.POST.get('responsible')
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        saved_flag = False
        update_flag = False
        
        with connection.cursor() as cursor:
        
            for i in range(count):
                active = 1 if request.POST.get(f'active_{i}') else None
                ques_id = request.POST.get(f'ques_id_{i}')
                
                fetch = """ select * from PPM_Ques_Right where EmpCode = %s and Responsible = %s and Ques_Id = %s  """
                cursor.execute(fetch,(emp_code, responsible, ques_id))
                is_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if active and ques_id:

                    if is_data:
                        update = """ update PPM_Ques_Right set Active =  %s, Update_By = %s, Updated_On = %s where EmpCode = %s and 
                                        Responsible = %s and Ques_Id = %s """
                        cursor.execute(update, (active, entry_by, entry_on, emp_code, responsible, ques_id))
                        
                        update_flag = True
                    else:
                        insert = """ insert into PPM_Ques_Right(EmpCode, Responsible, Ques_Id, Active, Entry_By, Entry_On) 
                                        values(%s, %s, %s, %s, %s, %s) """
                        cursor.execute(insert, (emp_code, responsible, ques_id, active, entry_by, entry_on))
                        
                        saved_flag = True
                            
                elif ques_id and not active:
                    if is_data:
                        update = """ update PPM_Ques_Right set Active =  %s, Update_By = %s, Updated_On = %s where EmpCode = %s and 
                                        Responsible = %s and Ques_Id = %s """
                        cursor.execute(update, (0, entry_by, entry_on, emp_code, responsible, ques_id))
                        
                        update_flag = True
                        
            cursor.close()
            
        if saved_flag:
            messages.success(request, 'Data has Been Saved Successfully')
            
        elif update_flag:
            messages.warning(request, 'Data has Been Updated Successfully')
        
                    
        return redirect('PPMQuesRightPage')