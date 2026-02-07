from django.shortcuts import render, redirect
from django.views import View
from django.db.models import F
from Database.models import *
from django.db import connection
from django.contrib import messages

class BuyerWiseMailsView(View):
    def get(self, request):
        
        Mt_Id = request.GET.get('Mt_Id')
        
        dropdown_buyer = GlobalPermissions.objects.filter(deleted = False,perm_type = "Buyer",
            user_id = request.session.get('userid')).values(apps_buyer_code = F("buyer_code__app_buyer_code"),
                buyer_name = F("buyer_code__buyer_name")).order_by('buyer_code__buyer_name')
            
        dropdown_merchant = Employee.objects.filter(active = True, emp_desg__desg_name = 'MERCHANT').values('empcode', 'empname').order_by('empname')
        dropdown_fabric = Employee.objects.filter(active = True, emp_dept__dept_name = 'FABRIC').values('empcode', 'empname').order_by('empname')
        
        with connection.cursor() as cursor:
            
            sql_merchant = """ Select DISTINCT MERCHANDISER from appsdata.dbo.ORDER_MT """
            cursor.execute(sql_merchant)
            head_merchant = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            # -------------------------- [ Selected data for Updation ] -------------------------------
            sql_selected = """ Select Mt.Id as Mt_Id, Mt.App_Buyer_Code, B.Buyer_Name, Mt.Merchant_Head, Mt.Merchant_Name, Mt.Mail_To AS Merchant_Mails_To, Mt.Mail_CC AS Merchant_Mail_CC, 
                                    Mt.Status as Active, Mt.Fabric_Head, Mt.Fabric_Head_Mail, Mt.Fabric_Merch_Mail as Fabric_Mail_CC, Mt.QA_Tech_Mail, Mt.Accessories_Mail 
                                    from Mails_Mt Mt
								    JOIN Buyer_Mt B on Mt.App_Buyer_Code = B.App_Buyer_Code
                                    WHERE Mt.Id = %s """
            cursor.execute(sql_selected, (Mt_Id, ))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            
            # -------------------------- [ full table_record ] -------------------------------
            sql_mails = """ Select Mt.Id as Mt_Id, Mt.App_Buyer_Code, B.Buyer_Name, Mt.Merchant_Head, Mt.Merchant_Name, Mt.Mail_To AS Merchant_Mails_To, Mt.Mail_CC AS Merchant_Mail_CC, 
                                Mt.Status as Active, Mt.Fabric_Head, Mt.Fabric_Head_Mail, Mt.Fabric_Merch_Mail as Fabric_Mail_CC, Mt.QA_Tech_Mail, Mt.Accessories_Mail 
                                from Mails_Mt Mt
								JOIN Buyer_Mt B on Mt.App_Buyer_Code = B.App_Buyer_Code """
                                
            cursor.execute(sql_mails)
            Mails_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
        search_indices = list(range(12))
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'dropdown_buyer' : dropdown_buyer,
            'dropdown_merchant' : dropdown_merchant,
            "dropdown_fabric": dropdown_fabric,
            "Mails_data": Mails_data,
            "selected_data": selected_data,
            "head_merchant":head_merchant,
            'search_indices' : search_indices,
            # # "country": country,
        }
        
        return render(request, "mails_mt.html", context)
    
    def post(self, request):
        
        Mt_Id = request.POST.get('Mt_Id')
        
        apps_buyer_code = request.POST.get('buyer_code')
        merchant_head = request.POST.get('merchant_head')
        merchant_id = request.POST.get('merchant_name')
        merch_mail_to = request.POST.get('merch_mail_to')
        merch_mail_cc = request.POST.get('merch_mail_cc')
        fabric_head = request.POST.get('fabric_head')
        fabric_mail_to = request.POST.get('fabric_mail_to')
        fabric_mail_cc = request.POST.get('fabric_mail_cc')
        QA_tech_mail = request.POST.get('QA_tech_mail')
        accessory_mail = request.POST.get('accessory_mail')
        active = request.POST.get('active')
        
        buyer_code = Buyer_Mt.objects.filter(app_buyer_code = apps_buyer_code).values('buyer_code').first()
        buyer_code = buyer_code['buyer_code']
        
        merchant_name = Employee.objects.filter(empcode = merchant_id).values('empname').first()
        merchant_name = merchant_name['empname']
        
        with connection.cursor() as cursor:
            
            if not Mt_Id:
                
                sql_insert = """ Insert into Mails_Mt (Buyer_Code, App_Buyer_Code, Merchant_Head, Merchant_Name, Fabric_Head, Mail_To, 
                                        Mail_CC, Status, Merchant_ID, Fabric_Head_Mail, Fabric_Merch_Mail, QA_Tech_Mail, Accessories_Mail) 
                                        Values(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) """
                                        
                cursor.execute(sql_insert, (buyer_code, apps_buyer_code, merchant_head, merchant_name, fabric_head, merch_mail_to, 
                                            merch_mail_cc, active, merchant_id, fabric_mail_to, fabric_mail_cc, QA_tech_mail, accessory_mail))
                
                messages.success(request, 'Data has been Saved Successfully')
            else:
                
                sql_update = """ Update Mails_Mt Set Buyer_Code = %s, App_Buyer_Code = %s, Merchant_Head = %s, Merchant_Name = %s, Fabric_Head = %s, Mail_To = %s, 
                                        Mail_CC = %s, Status = %s, Merchant_ID = %s, Fabric_Head_Mail = %s, Fabric_Merch_Mail = %s, QA_Tech_Mail = %s, Accessories_Mail = %s 
                                    where Id = %s """
                                    
                cursor.execute(sql_update, (buyer_code, apps_buyer_code, merchant_head, merchant_name, fabric_head, merch_mail_to, 
                                            merch_mail_cc, active, merchant_id, fabric_mail_to, fabric_mail_cc, QA_tech_mail, accessory_mail, Mt_Id))
                
                messages.success(request, 'Data has been Updated Successfully')
                
        return redirect("BuyerWiseMailsPage")