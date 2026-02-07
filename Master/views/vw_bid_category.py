from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class BidCategoryView(View):
    def get(self,request):
        
        category_id = request.GET.get('category_id')
        
        with connection.cursor() as cursor:
            
            bid_type = """ select Id, Bid_Type from BID_Type where Active = 1 """
            cursor.execute(bid_type)
            dropdown_bidtype = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            sql = """ select C.*,T.BID_Type from Bid_Category C
                        join BID_Type T on C.Bid_Type_Code = T.Id
                        where C.active = 1 """
            cursor.execute(sql)
            data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            print(data)
            
            sql_1 = """ select * from Bid_Category where Cat_Code = %s """
            cursor.execute(sql_1,(category_id,))
            selected_data = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        search_indices = list(range(4))
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'search_indices': search_indices,
            'selected_data': selected_data,
            'dropdown_bidtype': dropdown_bidtype,
            'data': data,
        }
        return render(request,'bid_category.html',context)
    
    def post(self,request):
        
        category_id = request.POST.get('category_id')
        category_name = request.POST.get('category_name')
        bid_type = request.POST.get('bid_type')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not category_id:
                
                check_saved = """ select * from Bid_Category where Cat_Name = %s """
                cursor.execute(check_saved,(category_name,))
                is_exists = [{cursor.description[i][0]: value for i,value in enumerate(row)} for row in cursor.fetchall()]
                
                
                if is_exists:
                    messages.warning(request,f'Entry for the Category {category_name} already exists')
                    return redirect('BidCategoryPage')
                
                
                fetch = """ select Cat_Code from Bid_Category order by Cat_Code desc """
                cursor.execute(fetch)
                last_id = cursor.fetchone()
                
                
                if not last_id:
                    category_id = 1 
                else:
                    category_id = int(last_id[0]) + 1
                    
                
                sql = """ insert into Bid_Category(Cat_Code, Cat_Name, Bid_Type_Code, Active) Values(%s,%s,%s,%s) """
                cursor.execute(sql,(category_id,category_name,bid_type, active))
                
                messages.success(request,'Data Has been saved successfully')
                
            else:
                update = """ update Bid_Category set Cat_Name = %s, Bid_Type_Code = %s, Active = %s where Cat_Code = %s """
                cursor.execute(update,(category_name,bid_type,active,category_id))
                
                messages.warning(request,'Data Has been updated successfully')
                
        return redirect('BidCategoryPage')