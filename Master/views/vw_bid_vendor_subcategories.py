from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class BidVendorSubCategoriesView(View):
    def get(self,request):
        
        vendor_code = request.GET.get('vendor_code')
        sub_category = request.GET.get('sub_category')
        
        with connection.cursor() as cursor:

            # Vendor Dropdown
            sql_1 = """ select V.Vendor_Code, V.Vendor_Name, V.Category, C.Cat_Name, V.Mobile_No, V.Email, S.State_Name, V.Entry_On  from BID_Vendor V
	                        join Bid_Category C on V.Category = C.Cat_Code 
                            join State S on V.State = S.Code_Id
                            where Vendor_Code = %s """
            cursor.execute(sql_1,(vendor_code,))
            vendor_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            print(vendor_data)
            
            
            # Saved Records 
            fetch = """ select SS.Id, SS.Vendor_Code, V.Vendor_Name, SS.Cat_Code, C.Cat_Name, SS.Sub_Cat_Code, S.Sub_Cat_Name, SS.Active 
                            from Bid_Vendor_SubCategories SS
                            join BID_Vendor V on SS.Vendor_Code = V.Vendor_Code
                            join Bid_Category C on SS.Cat_Code = C.Cat_Code
                            join Bid_SubCategory S on SS.Sub_Cat_Code = S.Sub_Cat_Code
                            where V.Vendor_Code = %s """
                            
            cursor.execute(fetch,(vendor_code,))
            data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            #selected record
            fetch_1 = """ select * from Bid_Vendor_SubCategories where Vendor_Code = %s and Sub_Cat_Code = %s """
            cursor.execute(fetch_1,(vendor_code,sub_category))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            print('selected_data',selected_data)
            
            sql = """ select * from Bid_SubCategory where Active = 1 """
            cursor.execute(sql)
            daa = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            result = []
            
            for row in vendor_data:
                is_exists = False
                for item in daa:
                    if row['Category'] == item['Cat_Code']:
                        is_exists = True
                        result.append({
                            'Sub_Cat_Code': item['Sub_Cat_Code'],
                            'Sub_Cat_Name': item['Sub_Cat_Name']
                        })
                        
                    else:
                        continue
            
            # sub_categories of the vendor
            sql_3 = """ select * from Bid_Vendor_SubCategories 
                            where Vendor_Code = %s """
            cursor.execute(sql_3,(vendor_code,))
            saved_categories = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
        
        search_indices = list(range(4))
        
        context = {
            "base_rights": request.base_rights,
            "show_input_block": True,
            'vendor_data': vendor_data,
            'search_indices': search_indices,
            'saved_categories': saved_categories,
            'result': result,
            'data': data,
            'selected_data': selected_data,
        }
        
        return render(request,'bid_vendor_subcategories.html',context)
    
    def post(self,request):
        
        category_id = request.POST.get('category_id')
        
        Vendor_Code = request.POST.get('Vendor_Code')
        Cat_Code = request.POST.get('Cat_Code')
        subcategory = request.POST.get('subcategory')
        active = request.POST.get('active') or 1
        
        # Get vendor_code from query parameters
        vendor_code = request.GET.get('vendor_code')
        
        with connection.cursor() as cursor:
            
            if not category_id:
                
                check = """ select * from Bid_Vendor_SubCategories where Vendor_Code = %s and Cat_Code = %s and Sub_Cat_Code = %s """
                cursor.execute(check,(Vendor_Code, Cat_Code, subcategory))
                is_exists = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if is_exists:
                    messages.warning(request,'SubCategory for the Vendor already exists')
                    return redirect(f"{request.path}?vendor_code={vendor_code}")
                
                else:
                    
                    insert = """ insert into Bid_Vendor_SubCategories(Vendor_Code, Cat_Code, Sub_Cat_Code, active) values(%s,%s,%s,%s) """
                    cursor.execute(insert,(Vendor_Code,Cat_Code,subcategory,active))
                    
                    messages.success(request,'Data has been saved succesfully')
                
            else:

                    update = """ UPDATE Bid_Vendor_SubCategories set  active = %s where Id = %s """
                    cursor.execute(update,(active,category_id))
                    messages.warning(request,'Data has been updated successfully')

        # return redirect('BidVendorSubCategoriesPage')
        
        # Redirect while keeping the 'vendor_code' parameter in the URL
        return redirect(f"{request.path}?vendor_code={vendor_code}")