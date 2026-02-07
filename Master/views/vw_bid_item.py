from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.http import JsonResponse
from django.contrib import messages

class BidItemView(View):
    def get(self,request):
        
        item_code = request.GET.get('item_code')
        
        with connection.cursor() as cursor:
            
            sql = """ select Cat_Code, Cat_Name from Bid_Category where Active = 1 """
            cursor.execute(sql)
            categories = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            records = """ select I.Id, I.Item_Category, C.Cat_Name, I.Item_SubCategory, S.Sub_Cat_Name, I.Item_Code, I.Item_Name, I.Active 
                            from Bid_Item I
                            join Bid_Category C on I.Item_Category = C.Cat_Code
                            join Bid_SubCategory S on I.Item_SubCategory = S.Sub_Cat_Code """
            cursor.execute(records)
            data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch = """ select * from Bid_Item where Item_Code = %s """
            cursor.execute(fetch,(item_code,))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            if call:= request.GET.get('call'):
                if call == 'get_subCategories':
                    Category = request.GET.get('Category')
                    
                    if Category:
                        sql_1 = """ select Sub_Cat_Code, Sub_Cat_Name from Bid_SubCategory where Active = 1 and Cat_Code = %s """
                        cursor.execute(sql_1,(Category,))
                        sub_categories = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                        
                        return JsonResponse(sub_categories,safe=False)
                    
                    else:
                        return JsonResponse([],safe=False)
                    
            cursor.close()
            
        search_indices = list(range(5))
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'categories': categories,
            'search_indices': search_indices,
            'data': data,
            'selected_data': selected_data,
        }
        
        return render(request,'bid_item.html',context)
    
    def post(self,request):
        
        bid_item_id = request.POST.get('bid_item_id')
        bid_item = request.POST.get('bid_item')
        item_category = request.POST.get('category_code')
        item_subCategory = request.POST.get('sub_category')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            
            if not bid_item_id:
                
                check_saved = """ select * from Bid_Item where Item_Name = %s and Item_Category = %s and Item_SubCategory = %s """
                cursor.execute(check_saved,(bid_item, item_category, item_subCategory))
                is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if is_exists:
                    messages.warning(request,'Entry for this selected pair already exists')
                    return redirect('BidItemPage')
                
                fetch_id = """ select Item_Code from Bid_Item order by Item_Code desc """
                cursor.execute(fetch_id)
                last_id = cursor.fetchone()
                
                if last_id:
                    bid_item_id = int(last_id[0]) + 1
                else:
                    bid_item_id = 1
                
                insert = """ insert into Bid_Item(Item_Category, Item_SubCategory, Item_Code, Item_Name, Active) values(%s,%s,%s,%s,%s) """
                cursor.execute(insert,(item_category, item_subCategory, bid_item_id, bid_item, active))

                messages.success(request,'Data Has been saved successfully')
            
            else:
                update = """ update Bid_Item set Item_Category = %s, Item_SubCategory = %s, Item_Name = %s, Active = %s where Item_Code = %s """
                cursor.execute(update,(item_category,item_subCategory,bid_item,active,bid_item_id))
                
                messages.warning(request,'Data Has been updated successfully')
                
            cursor.close()
            
        
        return redirect('BidItemPage')