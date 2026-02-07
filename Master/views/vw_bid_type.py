from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class BidTypeView(View):
    def get(self,request):
        
        bid_id = request.GET.get('bid_id')
        
        with connection.cursor() as cursor:
            
            fetch = """ select * from BID_Type """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql = """ select * from BID_Type where Id = %s """
            cursor.execute(sql,(bid_id,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        search_indices = list(range(3))

        context = {
            "base_rights": request.base_rights,
            "show_input_block": True,
            "selected_data": selected_data,
            'search_indices': search_indices,
            "data": data,
        }
        
        return render(request,'bid_type.html',context)
    
    def post(self,request):
        
        bid_id = request.POST.get('bid_id')
        bid_type = request.POST.get('bid_type')
        active = request.POST.get('active')
        
        
        with connection.cursor() as cursor:
            
            if not bid_id:
                
                fetch = """ select * from BID_Type where Bid_Type = %s """
                cursor.execute(fetch,(bid_type,))
                is_exists = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                if is_exists:
                    messages.warning(request,f'Entry for the [{bid_type}] already exists.')
                    return redirect('BidTypePage')

                sql = """ insert into BID_Type(Bid_Type,Active) values(%s,%s) """
                cursor.execute(sql,(bid_type,active))
                messages.success(request,'Data Has been Saved Successfully')
                
            else:
                sql = """ update BID_Type set Bid_Type = %s, Active = %s where Id = %s """
                cursor.execute(sql,(bid_type,active,bid_id))
                messages.warning(request,'Data Has been Updated Successfully')
            
            cursor.close()

        return redirect('BidTypePage')