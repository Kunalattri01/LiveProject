from django.views import View
from django.shortcuts import render , redirect
from Database.models import *
from django.db.models import F,IntegerField
from django.db import connections, connection
from django.http import JsonResponse
from django.contrib import messages
import datetime
import json
from django.db.models.functions import Cast, Substr
from UserInterface.utils import Export_Excel
from django.http import HttpResponse
from django.template.loader import render_to_string
from django.conf import settings
from django.core.mail import send_mail

class DesignReportView(View):
    def get(self,request):
        
        today = datetime.datetime.today()
        
        if today.month < 4:
            start_year = today.year - 1
        else:
            start_year = today.year

        from_date = request.GET.get('from_date') or datetime.datetime(start_year, 6, 1).date()
        to_date = request.GET.get('to_date') or datetime.datetime.now().date()
        
        # from_date = request.GET.get('from_date') or (datetime.datetime.now().date() - datetime.timedelta(30))
        # to_date = request.GET.get('to_date') or (datetime.datetime.now().date())
        buyer_name = request.GET.get('buyer')
        orderGrp = request.GET.get('orderGrp')
        special = GlobalPermissions.objects.filter(deleted=False,user_id=request.session.get('userid'),perm_type = "Other").values_list('perm_code',flat=True)
        search_indices = list(range(32))

        # ===================================== [ ajax for comments Dialogue box ] ======================================
        with connection.cursor() as cursor:
            if get:= request.GET.get('get'):
                if get == 'get_comments':
                    dev_code = request.GET.get('dev_code')
                    Comments = list(DesignComment.objects.filter(dev_code=dev_code).values('comment_by__empname','comment_Date','buyer_comment','ishman_comment','remark').order_by('comment_Date'))
                    return JsonResponse(Comments,safe=False)
                
                elif get == 'mail_data':
                    dev_code = request.GET.get('dev_code')
                    dev_code_str = ','.join([f"'{item.strip()}'" for item in dev_code.split(',')])

                    if dev_code:

                            mails = f""" select dt.Entry_By, dt.Is_Selected, dt.selection_Date, dt.Program_Rcv_Date, dt.Courier_Date, 
                                                    dt.Dev_Code, dt.Style_No ,b.Buyer_Name, E.EmpName from design_dt dt
                                                join Buyer_Mt B on dt.Buyer_Code = B.Buyer_Code
                                                Join EmployeeDetails E on dt.Entry_By = E.EmpCode
                                                    where dev_code in ({dev_code_str}) """
                            cursor.execute(mails)
                            mails_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            # sql_cc = """ select EmpName, Emp_Email from EmployeeDetails where Employee_Designation = 'desg/0004' AND Active = 1 AND EmpCode <> 'EMP/11' """
                            sql_cc = """ select EmpName, Emp_Email from EmployeeDetails where Employee_Designation In('desg/0004', 'desg/0005') AND Active = 1 AND EmpCode <> 'EMP/11' """
                            # sql_cc = """ select EmpName, Emp_Email from EmployeeDetails where EmpCode = 'EMP/5' """
                            cursor.execute(sql_cc)
                            dropdown_cc = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                            
                            context = { 'mails_data': mails_data, 'dropdown_cc': dropdown_cc }
                            
                            return JsonResponse(context, safe = False)
                        
                # elif get == 'send_mail_data':
                #     rows_json = request.GET.get('rows')
                #     rows = json.loads(rows_json)

                #     grouped_data = {}

                #     for row in rows:
                #         mail_to = row.get('mail_to')
                #         mail_buyer = row.get('mail_buyer')
                #         mail_style = row.get('mail_style')
                #         mail_dev = row.get('mail_dev')
                #         mail_content = row.get('mail_content')
                #         cc_members = row.get('cc_members')
                #         mail_selected = row.get('mail_selected')
                #         mail_selectDate = row.get('mail_selectDate')
                #         mail_rcvdate = row.get('mail_rcvdate')
                #         mail_courierdate = row.get('mail_courierdate')
                        
                #         if mail_rcvdate:
                #             mail_rcvdate = datetime.datetime.strptime(mail_rcvdate, '%Y-%m-%d').strftime('%d-%b-%y')
                            
                #         if mail_selectDate:
                #             mail_selectDate = datetime.datetime.strptime(mail_selectDate, '%Y-%m-%d').strftime('%d-%b-%y')
                            
                #         if mail_courierdate:
                #             mail_courierdate = datetime.datetime.strptime(mail_courierdate, '%Y-%m-%d').strftime('%d-%b-%y')

                #         if mail_to and mail_dev:
                #             if mail_to not in grouped_data:
                #                 grouped_data[mail_to] = []
                #             grouped_data[mail_to].append({
                #                 'dev': mail_dev,
                #                 'content': mail_content,
                #                 'buyer': mail_buyer,
                #                 'style': mail_style,
                #                 'selectDate': mail_selectDate,
                #                 'rcvdate': mail_rcvdate,
                #                 'courierdate': mail_courierdate,
                #             })

                #     cursor = connection.cursor()
                #     for mail_to, dev_content_list in grouped_data.items():
                #         fetch_mails = """ SELECT Emp_Email FROM EmployeeDetails WHERE EmpCode = %s """
                #         cursor.execute(fetch_mails, (mail_to,))
                #         email_row = cursor.fetchone()

                #         if email_row:
                #             emp_email = email_row[0].split(',')
                            
                #             if cc_members:
                #                 cc_members = cc_members
                #                 emp_email = emp_email + cc_members
                                
                #             # print('cc_members : ', cc_members)
                #             # print('emp_email : ', emp_email)
                                
                #             # Build plain text mail body
                #             mail_body = "Dear Receiver,\n\nPay Attention to your Developed samples:\n\n"
                #             for item in dev_content_list:
                #                 mail_body += (
                #                     f"Buyer: {item['buyer']}, "
                #                     f"Style: {item['style']}, "
                #                     f"Dev Code: {item['dev']}, "
                                    
                #                     f"Select Date: {item['selectDate']}, "
                #                     f"Rcv Date: {item['rcvdate']}, "
                #                     f"Courier Code: {item['courierdate']}, "
                #                     f"Content: {item['content']}\n"
                #                 )
                #             mail_body += "\nRegards,\nIshman International"

                #             # Build HTML mail body
                #             mail_body_html = "<p>Dear Receiver,</p><p>Pay Attention to your Developed samples:</p><table border='1' cellpadding='5' cellspacing='0'>"
                #             mail_body_html += """<tr style='background-color: #e8e8e8;'>
                #                                     <th>Buyer</th>
                #                                     <th>Dev Code</th>
                #                                     <th>Style</th>
                #                                     <th>Selected</th>
                #                                     <th>Rcv Date</th>
                #                                     <th>Courier Date</th>
                #                                     <th>Content</th>
                #                                 </tr>"""
                #             for item in dev_content_list:
                #                 mail_body_html += (
                #                     f"<tr>"
                #                     f"<td>{item['buyer']}</td>"
                #                     f"<td>{item['dev']}</td>"
                #                     f"<td>{item['style']}</td>"
                                    
                #                     f"<td>{item['selectDate']}</td>"
                #                     f"<td>{item['rcvdate']}</td>"
                #                     f"<td>{item['courierdate']}</td>"
                                    
                #                     f"<td>{item['content']}</td>"
                #                     f"</tr>"
                #                 )
                #             mail_body_html += "</table><p>Regards,<br>Ishman International<br>Ishan Dev Arora</p>"

                #             send_mail(
                #                 subject='Discussion/Action Required for the list Sampling Styles',
                #                 message=mail_body,  # plain text body
                #                 from_email=settings.EMAIL_HOST_USER,
                #                 recipient_list=emp_email,
                #                 html_message=mail_body_html,  # html body
                #                 fail_silently=False,
                #             )

                #         else:
                #             print(f"No email found for EmpCode {mail_to}")

                #     return JsonResponse({'status': 'Mail Sent Successfully'})

                else:
                    return JsonResponse([],safe=False)
        # ======================================= [ Reporting Showing Filteration ] =====================
        
        permitted_buyer = GlobalPermissions.objects.filter(perm_type = "Buyer",deleted= False, user_id = request.session.get('userid')).values_list('buyer_code',flat=True)
        if buyer_name and orderGrp:
            condition_filter = {
                'entry_date__date__gte': from_date,  
                'entry_date__date__lte': to_date,  
                'buyer_code': buyer_name,
                'order_grp': orderGrp
            }
        elif buyer_name :
            condition_filter = {
                'entry_date__date__gte': from_date,  
                'entry_date__date__lte': to_date,  
                'buyer_code': buyer_name,
            }
        else:
            condition_filter = {
                'entry_date__date__gte': from_date,  
                'entry_date__date__lte': to_date,
                'buyer_code__buyer_code__in': permitted_buyer,  
                
            }
            
        buyer_data = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",user_id = request.session.get('userid')).values("buyer_code",buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        orderGrp_data = OrderGroup.objects.filter(active=True).values('order_group_code','order_group_name')

        # ================================ [ PAYROLL Connection to fetch Designer name ] ===============================

        emp_ids = list(Design.objects.filter(**condition_filter,is_deleted=False)
                       .annotate(
                           dev_number = Cast(Substr('dev_code', 12), IntegerField())
                       )
                       .order_by('program_rcv_date')
                       .values("dev_code","buyer_code__buyer_name","designer",'booking_type','style_no','existing_style','shell_fab_qlty',
                                'final_garment_pic','lining_fab_qlty','quantity','program_rcv_date','buyer_comment','rcv_pic','rcv_pic2','rcv_pic3'
                                ,'rcv_pic4','rcv_pic5','ishman_comment','remark','ready_target_date','ready_date','courier_date','tracking_no','entry_date',
                                'entry_by__empname','target_submission_date',"design_type","order_grp__order_group_name","merchant_name__empname",'is_selected',
                                'selection_date', 'design_process__process_type','design_process__send_date','design_process__rcv_date','panel_code', 'has_counter', 'cloth_source')) 
        
        result = []
        for row in emp_ids:
            is_exists = False
            for item in result:
                if row['dev_code'] == item['dev_code']:
                    is_exists = True
                    
                    item['process_type'].append({
                        'design_process__process_type': row['design_process__process_type'], 
                        'design_process__send_date': row['design_process__send_date'], 
                        'design_process__rcv_date': row['design_process__rcv_date']
                    })
                    
            if not is_exists:
                result.append({
                    'dev_code': row['dev_code'],
                    'buyer_code__buyer_name': row['buyer_code__buyer_name'],
                    'designer': row['designer'],
                    'booking_type': row['booking_type'],
                    'style_no': row['style_no'],
                    'existing_style': row['existing_style'],
                    'shell_fab_qlty': row['shell_fab_qlty'],
                    'final_garment_pic': row['final_garment_pic'],
                    'lining_fab_qlty': row['lining_fab_qlty'],
                    'quantity': row['quantity'],
                    'program_rcv_date': row['program_rcv_date'],
                    'buyer_comment': row['buyer_comment'],
                    'rcv_pic': row['rcv_pic'],
                    'rcv_pic2': row['rcv_pic2'],
                    'rcv_pic3': row['rcv_pic3'],
                    'rcv_pic4': row['rcv_pic4'],
                    'rcv_pic5': row['rcv_pic5'],
                    'ishman_comment': row['ishman_comment'],
                    'remark': row['remark'],
                    'ready_target_date': row['ready_target_date'],
                    'ready_date': row['ready_date'],
                    'courier_date': row['courier_date'],
                    'tracking_no': row['tracking_no'],
                    'panel_code': row['panel_code'],
                    'entry_date': row['entry_date'],
                    'cloth_source': row['cloth_source'],
                    'entry_by__empname': row['entry_by__empname'],
                    'target_submission_date': row['target_submission_date'],
                    'design_type': row['design_type'],
                    'order_grp__order_group_name': row['order_grp__order_group_name'],
                    'merchant_name__empname': row['merchant_name__empname'],
                    'is_selected': row['is_selected'],
                    'selection_date': row['selection_date'],
                    'has_counter': row['has_counter'],
                    'process_type': [{
                        'design_process__process_type': row['design_process__process_type'], 
                        'design_process__send_date': row['design_process__send_date'], 
                        'design_process__rcv_date': row['design_process__rcv_date']
                    }],

                })
        
        # ================================ [ Adding Day Difference ] ================================
        current_date = datetime.datetime.now().date()
        
        for row in result:
            
            ready_target_date = row['ready_target_date']
            ready_date = row['ready_date']
            
            row['show_yellow'] = False  # default

            if isinstance(ready_target_date, datetime.date) and not ready_date:
                delta = (ready_target_date - current_date).days
                row['show_yellow'] = 0 <= delta <= 2

          
        for row in result:
            ready_date = row.get('ready_date')
            ready_target_date = row.get('ready_target_date')
            
            # Ensure both dates are not None and can be subtracted
            if ready_date and ready_target_date:
                # Convert to datetime if they are not already datetime objects
                if isinstance(ready_date, str):
                    ready_date = datetime.strptime(ready_date, '%Y-%m-%d')
                if isinstance(ready_target_date, str):
                    ready_target_date = datetime.strptime(ready_target_date, '%Y-%m-%d')
                
                # Calculate the difference in days
                day_difference = (ready_target_date - ready_date).days
                row['days_difference'] = day_difference
            else:
                row['days_difference'] = None  # If dates are missing, set the difference to None
                
                
        # Fetching designer names from payroll database and appending to each row
        with connections['PAYROLL'].cursor() as cursor:
            sql = f"""Select * From employee Where des_code IN(26,121,128,131,29,2,110)""" # mention the designation code of designers don't forget to do this
            cursor.execute(sql)
            employee_data = [{cursor.description[i][0] :  value  for i,value in enumerate(row)} for row in cursor.fetchall()]  # Fetch results
            cursor.close()

        for row in result:
            design_code = str(row['designer']).split(',')
            designer_names = ''
            for item in design_code:
                for val in employee_data:
                    if int(item) == int(val['pay_code']):
                        designer_names += val['name'] + ', '  # Adding a comma and space after each name
            designer_names = designer_names.rstrip(', ')  # Remove the last comma and space
            row['designer_names'] = designer_names
            
        
        
        # for import of the data in the excel including the images  
        if fetch:= request.GET.get('call'):

            if fetch == 'get_excel':
                target = request.GET.get('type')
                
                if target == 'Yourself':

                    img_max_size = (90, 90)
                    cell_height = 80
                    cell_width = 30

                elif target == 'Management':
                    img_max_size = (200, 200)
                    cell_height = 200
                    cell_width = 70
                    
                try:
                                                
                    headers = ['Dev Code', 'Buyer Name', 'Style No', 'Order Grp', 'Received Picture', 'Final Picture', 'Is Selected', 'Selection Date', 
                                    'Program Rcv Date', 'Courier Date', 'Tracking No', 'Design Type', 'Booking Type' , 'Existing Style No', 
                                        'Shell Fabric Qlty', 'Lining Fabric Qlty' ,'Quantity', 'Buyer Submission Date', 'Ready Target Date', 'Ready Date' ,
                                            'Days Difference', 'Merchant Name', 'Designer Name', 'Entry By']
                    
                    img_index = [4,5]  # Adjust indexes to match your image columns

                    datas = [[row['dev_code'],row['buyer_code__buyer_name'],row['style_no'],row['order_grp__order_group_name'],row['rcv_pic'],row['final_garment_pic'],
                                row['is_selected'],row['selection_date'],row['program_rcv_date'],row['courier_date'],row['tracking_no'],row['design_type'],
                                row['booking_type'],row['existing_style'],row['shell_fab_qlty'],row['lining_fab_qlty'],row['quantity'],row['target_submission_date'],
                                row['ready_target_date'],row['ready_date'],row['days_difference'],row['merchant_name__empname'],row['designer_names'],
                                row['entry_by__empname']] for row in result]
                    
                    # # 👉 Assign the return value to excel_buffer
                    excel_buffer = Export_Excel(datas, headers, image_indixes= img_index, max_size = img_max_size, img_cell_width = cell_width, img_cell_height = cell_height)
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
            "main_buttons":True,
            "base_rights": request.base_rights,
            "report_data": result,
            "buyer_data": buyer_data,
            "orderGrp_data": orderGrp_data,
            "from_date": from_date,
            "to_date": to_date,
            "search_indices": search_indices,
            "special" : special,
            'today': datetime.datetime.now().date()
        }
        return render(request,"report/designReport.html",context)
    
    def post(self,request):
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            print('post called')
            if call := request.POST.get('get'):
                print('post called 1')
                if call == 'send_mail_data':
                    print('post called 22')
                    rows_json = request.POST.get('rows')
                    rows = json.loads(rows_json)

                    grouped_data = {}

                    for row in rows:
                        mail_to = row.get('mail_to')
                        mail_buyer = row.get('mail_buyer')
                        mail_style = row.get('mail_style')
                        mail_dev = row.get('mail_dev')
                        mail_content = row.get('mail_content')
                        cc_members = row.get('cc_members')
                        mail_selected = row.get('mail_selected')
                        mail_selectDate = row.get('mail_selectDate')
                        mail_rcvdate = row.get('mail_rcvdate')
                        mail_courierdate = row.get('mail_courierdate')
                        
                        if mail_rcvdate:
                            mail_rcvdate = datetime.datetime.strptime(mail_rcvdate, '%Y-%m-%d').strftime('%d-%b-%y')
                            
                        if mail_selectDate:
                            mail_selectDate = datetime.datetime.strptime(mail_selectDate, '%Y-%m-%d').strftime('%d-%b-%y')
                            
                        if mail_courierdate:
                            mail_courierdate = datetime.datetime.strptime(mail_courierdate, '%Y-%m-%d').strftime('%d-%b-%y')

                        if mail_to and mail_dev:
                            if mail_to not in grouped_data:
                                grouped_data[mail_to] = []
                            grouped_data[mail_to].append({
                                'dev': mail_dev,
                                'content': mail_content,
                                'buyer': mail_buyer,
                                'style': mail_style,
                                'selectDate': mail_selectDate,
                                'rcvdate': mail_rcvdate,
                                'courierdate': mail_courierdate,
                            })

                    cursor = connection.cursor()
                    for mail_to, dev_content_list in grouped_data.items():
                        fetch_mails = """ SELECT Emp_Email FROM EmployeeDetails WHERE EmpCode = %s """
                        cursor.execute(fetch_mails, (mail_to,))
                        email_row = cursor.fetchone()

                        if email_row:
                            emp_email = email_row[0].split(',')
                            
                            if cc_members:
                                cc_members = cc_members
                                emp_email = emp_email + cc_members
                                
                            # print('cc_members : ', cc_members)
                            # print('emp_email : ', emp_email)
                                
                            # Build plain text mail body
                            mail_body = "Dear Receiver,\n\nPay Attention to your Developed samples:\n\n"
                            for item in dev_content_list:
                                mail_body += (
                                    f"Buyer: {item['buyer']}, "
                                    f"Style: {item['style']}, "
                                    f"Dev Code: {item['dev']}, "
                                    
                                    f"Select Date: {item['selectDate']}, "
                                    f"Rcv Date: {item['rcvdate']}, "
                                    f"Courier Code: {item['courierdate']}, "
                                    f"Content: {item['content']}\n"
                                )
                            mail_body += "\nRegards,\nIshman International"

                            # Build HTML mail body
                            mail_body_html = "<p>Dear Receiver,</p><p>Pay Attention to your Developed samples:</p><table border='1' cellpadding='5' cellspacing='0'>"
                            mail_body_html += """<tr style='background-color: #e8e8e8;'>
                                                    <th>Buyer</th>
                                                    <th>Dev Code</th>
                                                    <th>Style</th>
                                                    <th>Selected</th>
                                                    <th>Rcv Date</th>
                                                    <th>Courier Date</th>
                                                    <th>Content</th>
                                                </tr>"""
                            for item in dev_content_list:
                                mail_body_html += (
                                    f"<tr>"
                                    f"<td>{item['buyer']}</td>"
                                    f"<td>{item['dev']}</td>"
                                    f"<td>{item['style']}</td>"
                                    
                                    f"<td>{item['selectDate']}</td>"
                                    f"<td>{item['rcvdate']}</td>"
                                    f"<td>{item['courierdate']}</td>"
                                    
                                    f"<td>{item['content']}</td>"
                                    f"</tr>"
                                )
                            mail_body_html += "</table><p>Regards,<br>Ishman International<br>Ishan Dev Arora</p>"

                            send_mail(
                                subject='Discussion/Action Required for the list Sampling Styles',
                                message=mail_body,  # plain text body
                                from_email=settings.EMAIL_HOST_USER,
                                recipient_list=emp_email,
                                html_message=mail_body_html,  # html body
                                fail_silently=False,
                            )

                        else:
                            print(f"No email found for EmpCode {mail_to}")

                    return JsonResponse({'status': 'Mail Sent Successfully'})
    
        else:   
        
            counter = request.POST.get('counter')
            
            for i in range(int(counter)):
                
                dev_code = request.POST.get(f"dev_code[{i}]")
                courier_date = request.POST.get(f'courier_date[{i}]')
                tracking_no = request.POST.get(f'tracking_no[{i}]')
                is_selected = 1 if request.POST.get(f'selected[{i}]') == 'on' else 0
                selection_date = request.POST.get(f'selection_date[{i}]')
                update_time = datetime.datetime.now() 
                has_counter = 1 if request.POST.get(f'has_counter[{i}]') == 'on' else 0
                
                is_data = Design.objects.filter(dev_code = dev_code)
                
                process_count = request.POST.get(f'process_count_{i}') 

                if process_count:
                    process_count = int(process_count)
                
                    for j in range(process_count):
                        
                        process_in = request.POST.get(f'process_in_{i}_{j}') or None
                        process_out = request.POST.get(f'process_out_{i}_{j}') or None
                        process_name = request.POST.get(f'process_name_{i}_{j}')
                        
                        if process_name:
                            process_name = process_name.strip()
                        
                        if process_in or process_out:

                            is_process = DesingProcess.objects.filter(dev_code= dev_code, process_type = process_name)

                            if is_process:
                                is_process.update(send_date = process_in, rcv_date = process_out)
                                
                            if process_name == 'CUT AND SEW':
                                not_ready = Design.objects.filter(dev_code=dev_code, ready_date__isnull=True)
                                if not_ready:
                                    not_ready.update(ready_date = process_out)
                        
                if courier_date or tracking_no:

                    if is_data.exists():
                        is_data.update(tracking_no = tracking_no,
                                    courier_date = courier_date,
                                    update_date = update_time,
                                    updated_by = Employee.objects.get(empcode = request.session.get('userid'))
                                    )
                        
                if is_selected and selection_date:
                    
                    is_data = Design.objects.filter(dev_code = dev_code)
                    
                    if is_data.exists():
                        
                        is_data.update(is_selected = is_selected,
                                    selection_date = selection_date,
                                    update_date = update_time,
                                    updated_by = Employee.objects.get(empcode = request.session.get('userid'))
                                    )
                        
                if has_counter:
                    if is_data.exists():
                        is_data.update(has_counter = has_counter,
                                    update_date = update_time,
                                    updated_by = Employee.objects.get(empcode = request.session.get('userid'))
                                    )
                        
            messages.warning(request,'Data has been Updated Successfully.')
            
        # return redirect("DesignReportPage")
        return redirect(request.get_full_path())