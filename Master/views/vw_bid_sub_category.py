from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class BidSubCategoryView(View):
    def get(self,request):
        
        sub_category_id = request.GET.get('subcategory_id')
        
        with connection.cursor() as cursor:
            # dropdown options
            sql = """ select Cat_Code, Cat_Name from Bid_Category where active = 1 order by Cat_Name """
            cursor.execute(sql)
            categories = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # table_data
            fetch = """ select Sc.*,C.Cat_Name from Bid_SubCategory SC
                        join Bid_Category C on SC.Cat_Code = C.Cat_Code """
            cursor.execute(fetch)
            data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            # selected_data
            get_saved = """ select * from Bid_SubCategory where Sub_Cat_Code = %s """
            cursor.execute(get_saved,(sub_category_id,))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        search_indices = list(range(4))
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'search_indices': search_indices,
            'categories': categories,
            'selected_data': selected_data,
            'data': data,
        }
        
        return render(request,'bid_sub_category.html',context)
    
    def post(self,request):
        
        sub_category_id = request.POST.get('sub_category_id')
        sub_category_name = request.POST.get('sub_category_name')
        category_code = request.POST.get('category_code')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            check_saved = """ select Sub_Cat_Code from Bid_SubCategory where Cat_Code = %s and Sub_Cat_Name = %s """
            cursor.execute(check_saved,(category_code, sub_category_name))
            is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if is_exists:
                
                messages.warning(request,'Entry for the selected pair already exists')
                return redirect('BidSubCategoryPage')
            
            if not sub_category_id:
                
                sql = """ select Sub_Cat_Code from Bid_SubCategory order by Sub_Cat_Code desc  """
                cursor.execute(sql)
                last_id = cursor.fetchone()                
                
                if last_id:
                    sub_category_id = int(last_id[0]) + 1
                else:
                    sub_category_id = 1
                
                sql = """ insert into Bid_SubCategory(Sub_Cat_Code, Cat_Code, Sub_Cat_Name, Active) values(%s,%s,%s,%s)  """
                cursor.execute(sql,(sub_category_id, category_code, sub_category_name, active))
                
                messages.success(request,'Data Has been saved successfully')
                
            else:
                
                update = """ update Bid_SubCategory set Sub_Cat_Name = %s, Cat_Code = %s, Active = %s where Sub_Cat_Code = %s """
                cursor.execute(update,(sub_category_name, category_code, active, sub_category_id))
                
                messages.warning(request,'Data has been Updated Successfully')
        
        return redirect('BidSubCategoryPage')