from django.views import View
from django.shortcuts import render, redirect
from Database.models import *
from django.contrib import messages
from django.utils import timezone

class ProductView(View):
    def get(self,request):
        
        search_indices = list(range(7))
        product_data = Product_Mt.objects.all()
        selected_data = Product_Mt.objects.filter(code_id = request.GET.get('code_id')).first()
        
        context = {
            "base_rights" : request.base_rights,
            "show_input_block": True,
            'product_data': product_data,
            'search_indices': search_indices,
            'selected_data': selected_data,
        }
        return render(request,'product.html',context)
    
    def post(self,request):
        code_id = request.POST.get('code_id')
        product_name = request.POST.get('product_name')
        active = request.POST.get('active')
        
        if not code_id:
            last_code = Product_Mt.objects.values('code_id').last()
            code_id = int(last_code['code_id'])+ 1 if last_code else 1
            
        data = {
            'product_name': product_name,
            'active': active
        }
        is_exists = Product_Mt.objects.filter(product_name=product_name)
        is_data = Product_Mt.objects.filter(code_id=code_id)
        
        if is_data.exists():
            is_data.update(**data,modified_by = Employee.objects.get(empcode = request.session.get('userid')), modified_at = timezone.now())
            messages.warning(request,'Data has been updated successfully')
            
        elif is_exists.exists():
            messages.warning(request,f'Entry for the Product {product_name} already exists')
            return redirect('ProductPage')
        
        else:
            Product_Mt.objects.create(**data,code_id=code_id,entry_by = Employee.objects.get(empcode = request.session.get('userid')))
            messages.success(request,'Data has been saved successfully')

        return redirect('ProductPage')