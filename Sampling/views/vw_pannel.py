from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.db.models import F
from django.db import connection
from datetime import datetime
from django.contrib import messages
from django.http import JsonResponse
from django.core.files.storage import FileSystemStorage
from django.conf import settings
from django.utils.dateparse import parse_datetime
import os

class PannelView(View):
    def get(self,request):

        current_date = datetime.now().date()

        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False, perm_type = "Buyer",user_id = request.session.get('userid')).values(buyercode = F("buyer_code__app_buyer_code"),buyer_name =F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
        dropdown_shell = FabricQuality.objects.filter(active = True,is_lining=False).values('quality_name').order_by('quality_name')
        dropdown_lining = FabricQuality.objects.filter(active = True,is_lining=True).values('quality_name').order_by('quality_name')
        dropdown_orderGrp = OrderGroup.objects.filter(active=True).values('order_group_code','order_group_name').order_by('order_group_name')
        
        fab_activity = FabricActivity.objects.filter(active=True).values("activity_code","activity_name",'code_id').order_by('seq_no')
        
        with connection.cursor() as cursor:
            
            # ---------------- [ Vendor Dropdown ] ----------------------------------
            sql_vendor = """ select VENDOR_CODE, VENDOR_NAME, ALTER_VENDOR_NAME, VENDOR_GROUP 
                                from appsdata.dbo.APVENDOR_MT 
                                    where VEN_ACTIVE = 'Y' -- AND VENDOR_GROUP IN ('OH-WORK','INH-WORK','PR-WORK') """
            cursor.execute(sql_vendor)
            dropdown_vendor = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # ---------------- [ Update Record ] -----------------------------------
            if call:= request.GET.get('call'):
                if call == 'get_data':
                    if panel_code:= request.GET.get('panel_code'):
                        sql_report = """ select M.Panel_Code, M.Panel_Type, M.Buyer_Code, M.Order_Group_Code, M.Lining_Fabric, M.Shell_Fabric, M.Qty, M.Rcv_Date as Receiving_Date, 
                                            M.Buyer_Submission_Date, M.Ready_Target_Date, M.Ready_Date, M.Comments, --- M.Rcv_Pic, M.Final_Pic, M.artwork_pic,
                                            SUBSTRING(M.Rcv_Pic, 22, LEN(M.Rcv_Pic)) AS Rcv_Pic,
                                            SUBSTRING(M.Final_Pic, 22, LEN(M.Final_Pic)) AS Final_Pic,
                                            SUBSTRING(M.artwork_pic, 22, LEN(M.artwork_pic)) AS artwork_pic,
                                            D.Activity_Id, A.Activity_Name, D.Process , D.Vendor_Code, D.Send_Date, D.Rcv_Date from Pannel_Mt M
                                            JOIN Pannel_Dt D ON M.Panel_Code = D.Panel_Code
                                            JOIN FabricActivity A ON D.Activity_Id = A.Code_Id
                                            where M.Panel_Code = %s """
                                            
                        cursor.execute(sql_report, (panel_code, ))
                        report_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        result = []
                        for row in report_data:
                            is_exists = False
                            for item in result:
                                if row['Panel_Code'] == item['Panel_Code']:
                                    item['Activities'].append(str(row['Activity_Id']))
                                    item['Details'].append({
                                        'Activity_Id' : row['Activity_Id'], 
                                        'Activity_Name': row['Activity_Name'],
                                        'Process' : row['Process'], 
                                        'Vendor_Code': row['Vendor_Code'],
                                        'Send_Date' : row['Send_Date'], 
                                        'Rcv_Date': row['Rcv_Date']
                                    }) 
                                    is_exists = True
                                    break
                                    
                            if not is_exists:
                                result.append({
                                    'Panel_Code': row['Panel_Code'],
                                    'Panel_Type': row['Panel_Type'],
                                    'Buyer_Code': row['Buyer_Code'],
                                    'Order_Group_Code': row['Order_Group_Code'],
                                    'Shell_Fabric': row['Shell_Fabric'],
                                    'Lining_Fabric': row['Lining_Fabric'],
                                    'Qty': row['Qty'],
                                    'Receiving_Date': row['Receiving_Date'],
                                    'Buyer_Submission_Date': row['Buyer_Submission_Date'],
                                    'Ready_Target_Date': row['Ready_Target_Date'],
                                    'Ready_Date': row['Ready_Date'],
                                    'Comments': row['Comments'],
                                    'Rcv_Pic': row['Rcv_Pic'],
                                    'Final_Pic': row['Final_Pic'],
                                    'artwork_pic': row['artwork_pic'],
                                    'Activities': [str(row['Activity_Id'])],
                                    'Details': [{ 
                                                    'Activity_Id' : row['Activity_Id'], 
                                                    'Activity_Name': row['Activity_Name'],
                                                    'Process' : row['Process'], 
                                                    'Vendor_Code': row['Vendor_Code'],
                                                    'Send_Date' : row['Send_Date'], 
                                                    'Rcv_Date': row['Rcv_Date']
                                                }]
                                })
                        return JsonResponse(result ,safe=False)
        
        context = {
            "show_input_block": True,
            "base_rights": request.base_rights,
            'dropdown_buyer': dropdown_buyer,
            'dropdown_shell': dropdown_shell,
            'dropdown_lining': dropdown_lining,
            'dropdown_orderGrp' : dropdown_orderGrp,
            'fab_activity' : fab_activity,
            'dropdown_vendor' : dropdown_vendor,
            'current_date': current_date,
        }
        
        return render(request, 'pannel.html', context)
    
    def post(self, request):
        
        # Define the upload folder
        UPLOAD_FOLDER = os.path.join('assets', 'static', 'media', 'Panel')

        # Create FileSystemStorage object
        fs = FileSystemStorage(
                location=os.path.join(settings.BASE_DIR, UPLOAD_FOLDER),
                base_url=os.path.join(settings.STATIC_URL, 'media/Panel/')  # ‹–– add this
        )
        
        formatted_date = datetime.now().date().strftime('%d%m%y')
        
        entry_on = datetime.now()
        entry_by = request.session.get('userid')
        
        counter = int(request.POST.get('count'))
        panel_code = request.POST.get('panel_code')
        panel_name = request.POST.get('panel_name')
        
        pannel_type = request.POST.get('pannel_type')
        buyer_code = request.POST.get('buyer_code')
        order_grp = request.POST.get('order_grp')
        shell_fab = request.POST.getlist('shell_fab')
        lining_fab = request.POST.getlist('lining_fab')
        qty = request.POST.get('qty')
        receiving_date = request.POST.get('rcv_date') or None
        buyer_submission_date = request.POST.get('buyer_submission_date') or None
        ready_target_date = request.POST.get('ready_target_date') or None
        ready_date = request.POST.get('ready_date') or None
        comments = request.POST.get('comments')
        rcv_pic = request.FILES.get('rcv_pic')
        final_pic = request.FILES.get('final_pic')
        artwork_pic = request.FILES.get('artwork_pic')
        
        activity_type = request.POST.getlist('activity_type')
        
        shell_fab = ','.join(shell_fab)
        lining_fab = ','.join(lining_fab)
        
        update_cols = ["Ready_Date = %s"]
        params      = [ready_date]
        
        if rcv_pic:
            rcv_pic = fs.save(rcv_pic.name, rcv_pic)  # Save the file in the Panel folder
            rcv_pic = fs.url(rcv_pic)  # Get the relative URL of the saved file
            
            update_cols.append("Rcv_Pic = %s")
            params.append(rcv_pic)

        if final_pic:
            final_pic = fs.save(final_pic.name, final_pic)  # Save the file in the Panel folder
            final_pic = fs.url(final_pic)  # Get the relative URL of the saved file
            
            update_cols.append("Final_Pic = %s")
            params.append(final_pic)

        if artwork_pic:
            artwork_pic = fs.save(artwork_pic.name, artwork_pic)  # Save the file in the Panel folder
            artwork_pic = fs.url(artwork_pic)  # Get the relative URL of the saved file
            
            update_cols.append("artwork_pic = %s")
            params.append(artwork_pic)
        
        update_cols.extend(["update_By = %s", "Update_On = %s"])
        params.extend([entry_by, entry_on, panel_code])
        
        
        saved_flag = False
        update_flag = False
        updation = True if panel_code else False
        
        with connection.cursor() as cursor:
            
            if not panel_code:
                
                sql_code = """ SELECT ISNULL(MAX(Code_Id), 0) + 1 AS Code_Id FROM Pannel_Mt;  """
                cursor.execute(sql_code)
                Code_Id = cursor.fetchone()[0]
                
                panel_code = f'PNL/{formatted_date}/{Code_Id}'
                panel_name = f'ISH-PANEL-{Code_Id}'
                
                insert_mt = """ insert into Pannel_Mt( Code_Id, Panel_Code, Panel_Name, Panel_Type, Buyer_Code, Order_Group_Code, Shell_Fabric, 
                                    Lining_Fabric, Qty, Rcv_Date, Buyer_Submission_Date, Ready_Target_Date, Ready_Date, Rcv_Pic, Final_Pic, artwork_pic,
                                    Comments, Entry_By, Entry_On) Values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                    
                cursor.execute(insert_mt, (Code_Id, panel_code, panel_name, pannel_type, buyer_code, order_grp, shell_fab, lining_fab, qty, 
                                                receiving_date, buyer_submission_date, ready_target_date, ready_date, rcv_pic, final_pic, artwork_pic, 
                                                comments, entry_by, entry_on))
            
                saved_flag = True
                
            else :
                
                # update_mt = """ update Pannel_Mt set Ready_Date = %s, Rcv_Pic = %s, Final_Pic = %s, artwork_pic = %s,  update_By = %s, Update_On = %s where Panel_Code = %s """
                # cursor.execute(update_mt, (ready_date, rcv_pic, final_pic, artwork_pic, entry_by, entry_on, panel_code))
                
                update_mt = f"""UPDATE Pannel_Mt SET {', '.join(update_cols)} WHERE Panel_Code = %s"""
                cursor.execute(update_mt, params)
                
                update_flag = True
            
            for i in range(counter):
                
                activity_id = activity_type[i]
                process = request.POST.get(f'sub_type_{i}')
                vendor_code = request.POST.get(f'vendor_code_{i}')
                send_date = request.POST.get(f'send_date_{i}') or None
                rcv_date = request.POST.get(f'rcv_date_{i}') or None
                
                if activity_id:
                    
                    if not updation:
                        
                        insert_dt = """ insert into Pannel_Dt (Panel_Code, Activity_Id, Process, Vendor_Code, Send_Date, Rcv_Date, Entry_By, 
                                            Entry_On) values(%s, %s, %s, %s, %s, %s, %s, %s) """
                                            
                        cursor.execute(insert_dt , (panel_code, activity_id, process, vendor_code, send_date, rcv_date, entry_by, entry_on))

                        saved_flag = True
                        
                    else:
                        if rcv_date:
                            
                            update_dt = """ update Pannel_Dt set Rcv_date = %s, Send_Date = %s, update_By = %s, Update_On = %s where Panel_Code = %s and Activity_Id = %s """
                            cursor.execute(update_dt, (rcv_date, send_date, entry_by, entry_on, panel_code, activity_id))
                            
                            update_flag = True
                        
            cursor.close()
            
        if saved_flag:
            messages.success(request, 'Data Has been Saved Successfully')
        elif update_flag:
            messages.warning(request, 'Data Has been Updated Successfully')
        
                # print('activity_id : ',activity_id)
                # print('process : ',process)
                # print('vendor_code : ',vendor_code)
                # print('send_date : ',send_date)
                # print('rcv_date : ',rcv_date)
            
            # print('counter : ', counter)
            # print('panel_code : ', panel_code)
            # print('panel_name : ', panel_name)
            
            # print('pannel_type : ', pannel_type)
            # print('buyer_code : ', buyer_code)
            # print('order_grp : ', order_grp)
            # print('shell_fab : ', shell_fab)
            # print('lining_fab : ', lining_fab)
            # print('qty : ', qty)
            # print('receiving_date : ', receiving_date)
            # print('buyer_submission_date : ', buyer_submission_date)
            # print('ready_target_date : ', ready_target_date)
            # print('ready_date : ', ready_date)
            # print('comments : ', comments)
            # print('rcv_pic : ', rcv_pic)
            # print('final_pic : ', final_pic)
            
            # print('activity_type : ', activity_type)
                
        
        
        return redirect('PannelPage')