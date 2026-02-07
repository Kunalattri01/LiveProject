from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class PPM_ProcessView(View):
    def get(self, request):
        
        process_id = request.GET.get('process_id')
        
        with connection.cursor() as cursor:
            
            sql = """ select * from PPM_PROCESS_MT """
            cursor.execute(sql)
            process_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            selected = """ select * from PPM_PROCESS_MT where Id = %s """
            cursor.execute(selected,(process_id,))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
        
        search_indices = list(range(3))
        
        context = {
            'base_rights' : request.base_rights,
            'show_input_block' : True,
            'process_data' : process_data,
            'selected_data' : selected_data,
            'search_indices' : search_indices,
        }
        
        return render(request, 'ppm/ppm_process.html', context)
    
    def post(self, request):
        
        process_id = request.POST.get('process_id')
        
        seq_no = request.POST.get('seq_no')
        process = request.POST.get('process')
        active = request.POST.get('active')
        
        if seq_no and process and active:
            with connection.cursor() as cursor:
                if not process_id :

                    cursor.execute("""SELECT * FROM PPM_PROCESS_MT WHERE process = %s""", [process])
                    existing = cursor.fetchone()
                    
                    if not existing:
                        
                        insert = """ insert into PPM_PROCESS_MT(Process, Seq_no, Active) Values(%s, %s, %s) """
                        cursor.execute(insert,(process, seq_no, active))
                    
                        messages.success(request, 'Data Has been Saved Successfully')
                        
                    else:
                        messages.warning(request, 'Process already Exists')
                    
                else :
                        
                    update = """ update PPM_PROCESS_MT set Process = %s, Seq_no = %s, active = %s where Id = %s  """
                    cursor.execute(update,(process, seq_no, active, process_id))
                    
                    messages.warning(request, 'Data Has been Updated Successfully')
        
        return redirect('PPMProcessPage')