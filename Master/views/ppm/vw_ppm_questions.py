from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages
from datetime import datetime

class PPM_QuesView(View):
    def get(self, request):
        
        ques_id = request.GET.get('Ques_Id')
        
        with connection.cursor() as cursor:
            process = """ select Id, Process from PPM_PROCESS_MT where active = 1 order by Seq_No """
            cursor.execute(process)
            dropdown_process = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            ppm_question = """ select Q.*, P.Process from PPM_QUESTION_MT Q
                                join PPM_PROCESS_MT P on P.Id = Q.Process_Id """
            cursor.execute(ppm_question)
            question_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            selected = """ select * from PPM_QUESTION_MT where Ques_Id = %s """
            cursor.execute(selected,(ques_id,))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
        search_indices = list(range(12))
        
        context = {
            'base_rights' : request.base_rights,
            'show_input_block' : True,
            'question_data' : question_data,
            'selected_data' : selected_data,
            'search_indices' : search_indices,
            'dropdown_process' : dropdown_process
        }
        
        return render(request, 'ppm/ppm_questions.html', context)
    
    def post(self, request):
        
        ques_id = request.POST.get('ques_id')
        
        seq_no = request.POST.get('seq_no')
        ques = request.POST.get('ques')
        process = request.POST.get('process')
        title = request.POST.get('title')
        field_type = request.POST.get('field_type')
        field_value = request.POST.get('field_value')
        
        sub_ques = request.POST.get('sub_ques')
        sub_field_type = request.POST.get('sub_field_type')
        sub_field_value = request.POST.get('sub_field_value')
        
        responsible = request.POST.get('responsible')
        is_mandatory = request.POST.get('is_mandatory')
        active = request.POST.get('active')
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        
        with connection.cursor() as cursor:
            
            if not ques_id:
                
                last_code = """ SELECT 
                                COALESCE(MAX(CAST(RIGHT(Ques_Id, CHARINDEX('/', REVERSE(Ques_Id)) - 1) AS INT)), 0) + 1 AS NextNumber
                            FROM 
                                PPM_QUESTION_MT """
                cursor.execute(last_code)
                code_id = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                    
                ques_id = [row['NextNumber'] for row in code_id][0]
                
                insert = """ insert into PPM_QUESTION_MT( Seq_No, Ques_Id, Ques, Process_Id, Title, Field_Type, Field_Val, Sub_Ques, 
                                Sub_Field_Type, Sub_Field_Val, Responsible, Is_Mandatory, Active, Entry_By, Entry_On ) 
                                values ( %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s ) """
                                
                cursor.execute(insert, (seq_no, ques_id, ques, process, title, field_type, field_value, sub_ques, 
                                        sub_field_type, sub_field_value, responsible, is_mandatory, active, entry_by, entry_on))
                
                messages.success(request,'Data has been saved successfully')
                
            else:
                
                update = """ update PPM_QUESTION_MT set Seq_No = %s, Ques = %s, Process_Id = %s, Title = %s, Field_Type = %s, 
                                Field_Val = %s, Sub_Ques = %s,Sub_Field_Type = %s, Sub_Field_Val = %s, Responsible = %s, 
                                    Is_Mandatory = %s, Active = %s, Update_By = %s, Updated_On = %s where Ques_Id = %s  """
                
                cursor.execute(update,(seq_no, ques, process, title, field_type, field_value, sub_ques, 
                                        sub_field_type, sub_field_value, responsible, is_mandatory, active, entry_by, entry_on, ques_id))
                
                messages.warning(request,'Data has been updated successfully')
        
        return redirect('PPMQuesPage')