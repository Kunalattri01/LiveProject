from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from datetime import datetime
from django.contrib import messages
from Database.models import *

class BidVendorView(View):
    def get(self,request):
        
        vendor_code = request.GET.get('vendor_code')
        
        dropdown_state = State.objects.filter(active = True).values('code_id','state_name').order_by('state_name')
        
        with connection.cursor() as cursor:
            
            sql = """ select Cat_Code, Cat_Name from Bid_Category where Active = 1 order by Cat_Name  """
            cursor.execute(sql)
            vendor_category = [{cursor.description[i][0]: value for i,value in enumerate(row)}for row in cursor.fetchall()]
            
            sql_1 = """ select BV.*, BC.Cat_Name, S.State_Name
                        from BID_Vendor BV
                        join Bid_Category BC on BV.Category = BC.Cat_Code
                        join State S on BV.State = S.Code_Id """
                        
            cursor.execute(sql_1)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)}for row in cursor.fetchall()]
            
            print('data',data)
            
            fetch = """ select * from BID_Vendor where Vendor_Code = %s """
            cursor.execute(fetch,(vendor_code,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)}for row in cursor.fetchall()]
            
            cursor.close()
            
        search_indices = list(range(18))
            
        context = {
            "base_rights": request.base_rights,
            "show_input_block": True,
            'vendor_category': vendor_category,
            'dropdown_state': dropdown_state,
            'data': data,
            'selected_data': selected_data,
            'search_indices': search_indices,
        }
        
        return render(request,'bid_vendor.html',context)
    
    def post(self,request):
        
        Vendor_Code = request.POST.get('vendor_code')
        vendor_name = request.POST.get('vendor_name')
        alter_vendor_name = request.POST.get('alter_vendor_name')
        
        category = request.POST.get('category')
        phone = request.POST.get('phone')
        email_id = request.POST.get('email_id')
        pan_no = request.POST.get('pan_no')
        GST_no = request.POST.get('GST_no')
        address = request.POST.get('address')
        address1 = request.POST.get('address1')
        pin_code = request.POST.get('pin_code')
        state = request.POST.get('vendor_state')
        
        bank_name = request.POST.get('bank_name')
        account_no = request.POST.get('account_no')
        ifsc_code = request.POST.get('ifsc_code')
        bank_branch = request.POST.get('bank_branch')
        
        active = request.POST.get('active')
        
        current_date = datetime.now()
        entry_by = request.session.get('userid')
        
        with connection.cursor() as cursor:
            if not Vendor_Code:
                
                fetch = """ select Vendor_Code from BID_Vendor order by Vendor_Code desc """
                                
                cursor.execute(fetch)
                id_tuple = cursor.fetchone()
                
                if id_tuple:
                    Vendor_Code = int(id_tuple[0]) + 1
                    
                else:
                    Vendor_Code = 1
                
                insert = """ insert into BID_Vendor(Vendor_Code, Vendor_Name, Alter_Vendor_Name, Mobile_No, Email, GST_NO, Active, PAN_No, address, 
                                address1, PIN_Code, State, Bank_Name, Account_No, IFSC_Code, Branch_Name, Category, Entry_On, Entry_By) 
                                Values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) """
                
                cursor.execute(insert,(Vendor_Code, vendor_name, alter_vendor_name, phone, email_id, GST_no, active, pan_no, address, address1, pin_code
                                       ,state, bank_name, account_no, ifsc_code, bank_branch, category, current_date, entry_by))
                
                messages.success(request,'Data Has been Saved Successfully')
                            
            else:
                
                update = """ update BID_Vendor set Vendor_Name = %s, Alter_Vendor_Name = %s, Category = %s, Mobile_No = %s, Email = %s, PAN_No = %s, 
                                GST_NO = %s, address = %s, address1 = %s, PIN_Code = %s, State = %s, Active = %s, Bank_Name = %s, Account_No = %s, 
                                IFSC_Code = %s, Branch_Name = %s, Updated_By = %s, Updated_On = %s where Vendor_Code = %s """
                                
                cursor.execute(update,(vendor_name, alter_vendor_name, category, phone, email_id, pan_no, GST_no, address, address1, pin_code, state,
                                       active, bank_name, account_no, ifsc_code, bank_branch, entry_by, current_date, Vendor_Code))
                
                cursor.close()
                messages.warning(request,'Data Has been Updated Successfully')
            

        return redirect('BidVendorPage')