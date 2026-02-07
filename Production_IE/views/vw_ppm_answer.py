from django.views import View
from django.shortcuts import render, redirect
from django.db import connection, transaction
from datetime import datetime
from django.contrib import messages

class PPMAnswerView(View):
    def get(self, request):
        
        sheet_view = request.GET.get('view') or 'Report'
        empcode = request.session.get('userid')
        ppm_code = request.GET.get('ppm_code')

        with connection.cursor() as cursor:
            
            is_saved = """ select ANS_MT_ID from PPM_ANS_MT where PPM_CODE = %s """
            cursor.execute(is_saved,(ppm_code,))
            saved_id = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.execute(""" EXEC BindPpmQA @Responsible = %s, @Empode = %s, @PPM_Code = %s """, [sheet_view, empcode, ppm_code])
            report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.execute(""" EXEC BindPpmQA @Responsible = 'Input_Details', @PPM_Code = %s """, [ppm_code])
            input_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        # print(report_data) 
        report_final = {}
        # ========================== [ QA-Tech Data ] ==========================
        for row in report_data:
            process = row['Process']
            if process in report_final:
                report_final[process].append(row)
            else:
                report_final[process] = [row]
                
            # Optional: Add options split if needed per row (e.g. Field_Val exists in each row)
            if 'Field_Val' in row and row['Field_Val']:
                row['options'] = [opt.strip() for opt in row['Field_Val'].split(',')]
            else:
                row['options'] = []
                
        
        context = {
            'base_rights': request.base_rights,
            'input_data': input_data,
            'report_manager': report_final,
            'saved_id': saved_id
        }
        
        return render(request, 'ppm_answer.html', context)
    
    def post(self, request):
        
        entry_by = request.session.get('userid')
        entry_on = datetime.now()
        
        ans_mt_id = request.POST.get('ans_mt_id')
        sheet_view = request.GET.get('view')
        
        ppm_code = request.POST.get('ppm_code')
        unit_code = request.POST.get('unit_code')
        buyer_code = request.POST.get('buyer_code')
        style_no = request.POST.get('style_no')
        order_no = request.POST.get('order_no')
        merchant_code = request.POST.get('merchant_code')
        style_type = request.POST.get('order_type')
        
        process_count = int(request.POST.get('process_count', '10')) # important
        
        with transaction.atomic():

            with connection.cursor() as cursor:
                
                if not ans_mt_id:
                
                    mt_id = """ SELECT ISNULL(MAX(ANS_MT_ID), 0) + 1 AS Next_ANS_MT_ID
                                    FROM PPM_ANS_MT; """
                    cursor.execute(mt_id)
                    ans_mt_id = cursor.fetchone()[0]
                    
                    insert_mt = """ insert into PPM_ANS_MT(ANS_MT_ID, PPM_CODE, UNIT_CODE, BUYER_CODE, STYLE_NO, ORDER_NO, MERCHANT_CODE, 
                                        STYLE_STATUS, ENTRY_BY, ENTRY_DATE) values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)  """
                    
                    cursor.execute(insert_mt, (ans_mt_id, ppm_code, unit_code, buyer_code, style_no, order_no, merchant_code, 
                                                style_type, entry_by, entry_on))
                    
                    has_inserted = False
                    
                    for i in range(process_count):
                        ques_count = int(request.POST.get(f'ques_count_{i+1}'))
                        
                        for j in range(ques_count):
                            
                            ques_id  = request.POST.get(f'ques_{i+1}_{j+1}')
                            answer = request.POST.get(f'ans_{i+1}_{j+1}')
                            
                            sub_answer = request.POST.get(f'sub_ans_{i+1}_{j+1}') or ''
                            
                            if answer or sub_answer:
                                has_inserted = True
                                insert_dt = """ insert into PPM_ANS_DT(Ques_Id, ANS_MT_ID, ANS, SUB_ANS, ENTRY_BY, ENTRY_DATE) 
                                                    values(%s, %s, %s, %s, %s, %s) """
                                print('fjlkajfja')           
                                cursor.execute(insert_dt,(ques_id, ans_mt_id, answer, sub_answer, entry_by, entry_on))
                                
                    if not has_inserted:
                        raise ValueError("No answers provided")
                else:
                    
                    update_mt = """ update PPM_ANS_MT set UPDATE_BY = %s, UPDATE_DATE = %s where PPM_CODE = %s and ANS_MT_ID = %s """
                    cursor.execute(update_mt, (entry_by, entry_on, ppm_code, ans_mt_id))
                    
                    cursor.execute(""" EXEC BindPpmQA @Responsible = %s, @Empode = %s, @PPM_Code = %s """, [sheet_view, entry_by, ppm_code])
                    saved_record = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                    
                    # saved_map = {int(rec['Ques_Id']): rec for rec in saved_record}
                    
                    # Step 1: Create a quick lookup for existing answers by Ques_Id
                    saved_map = {int(rec['Ques_Id']): rec for rec in saved_record if rec['ANS'] is not None and rec['SUB_ANS'] is not None}
                    
                    for i in range(process_count):
                        ques_count = int(request.POST.get(f'ques_count_{i+1}'))

                        for j in range(ques_count):
                            ques_id = int(request.POST.get(f'ques_{i+1}_{j+1}'))
                            answer = request.POST.get(f'ans_{i+1}_{j+1}') or ''
                            sub_answer = request.POST.get(f'sub_ans_{i+1}_{j+1}') or ''

                            existing = saved_map.get(ques_id) # check if the data is saved or not 

                            if existing:
                                if (existing['ANS'] != answer and answer) or (existing['SUB_ANS'] != sub_answer and sub_answer):
                                    has_updated = True
                                    update_dt = """ UPDATE PPM_ANS_DT 
                                                    SET ANS = %s, SUB_ANS = %s, UPDATE_BY = %s, UPDATE_DATE = %s 
                                                    WHERE Ques_Id = %s AND ANS_MT_ID = %s """
                                    cursor.execute(update_dt, (answer, sub_answer, entry_by, entry_on, ques_id, ans_mt_id))
                                    print(f"Updated Ques_Id={ques_id}")
                            else:
                                if answer or sub_answer:
                                    has_updated = True
                                    insert_dt = """ INSERT INTO PPM_ANS_DT(Ques_Id, ANS_MT_ID, ANS, SUB_ANS, ENTRY_BY, ENTRY_DATE) 
                                                    VALUES(%s, %s, %s, %s, %s, %s) """
                                    cursor.execute(insert_dt, (ques_id, ans_mt_id, answer, sub_answer, entry_by, entry_on))
                                    print(f"Inserted new Ques_Id={ques_id}")

        return redirect(request.get_full_path())