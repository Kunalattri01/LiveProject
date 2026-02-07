from django.views import View
from django.shortcuts import render, redirect
from django.db import connection
from django.contrib import messages

class BidUOMView(View):
    def get(self,request):
        
        uom_id = request.GET.get('uom_id')
        
        with connection.cursor() as cursor:
            records = """ select * from UOM """
            cursor.execute(records)
            data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            fetch = """ select * from UOM where Id = %s """
            cursor.execute(fetch,(uom_id,))
            selected_data = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
            
            cursor.close()
            
        search_indices = list(range(4))
        
        context = {
            'base_rights': request.base_rights,
            'show_input_block': True,
            'search_indices': search_indices,
            'selected_data': selected_data,
            'data': data,
        }
        
        return render(request,'bid_uom.html',context)
    
    def post(self,request):
        
        uom_id = request.POST.get('uom_id')
        uom = request.POST.get('uom')
        uom_measure = request.POST.get('uom_measure')
        active = request.POST.get('active')
        
        with connection.cursor() as cursor:
            if not uom_id:
                
                exist = """ select * from UOM where UOM = %s and UOM_Measure = %s """
                cursor.execute(exist,(uom, uom_measure))
                is_exits = [{cursor.description[i][0]: value for i, value in enumerate(row)} for row in cursor.fetchall()]
                
                if is_exits:
                    messages.warning(request,'Entry for the pair already exists')
                    return redirect('BidUOMPage')
                
                else:
                    insert = """ insert into UOM(UOM, UOM_Measure, Active) values(%s,%s,%s) """
                    cursor.execute(insert,(uom, uom_measure, active))
                    messages.success(request,'Data has been saved successfully')
            
            else:
                update = """ update UOM set UOM = %s, UOM_Measure = %s, Active =%s where Id = %s  """
                cursor.execute(update,(uom, uom_measure, active, uom_id))
                
                messages.warning(request,'Data has been updated successfully')
                
            cursor.close()
        
        return redirect('BidUOMPage')