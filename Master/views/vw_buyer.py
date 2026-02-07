from django.shortcuts import render, redirect
from django.views import View
from Database.models import *
from django.contrib import messages
from django.utils import timezone

class BuyerView(View):
    def get(self, request):

        buyer_data = Buyer_Mt.objects.all()
        selected_data = Buyer_Mt.objects.filter(buyer_code = request.GET.get('buyer_code')).first()
        search_indices = list(range(9))

        context = {
            "buyer_data": buyer_data,
            "selected_data": selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
            "search_indices":search_indices,
        }
        return render(request, "buyer.html",context)


    def post(self, request):
        
        buyer_name = request.POST.get('buyer_name')
        buyer_code = request.POST.get('buyer_code')
        app_buyer_code = request.POST.get('app_buyer_code')
        currency_code = request.POST.get('currency_code')
        active = request.POST.get("active")

        if not buyer_code:
            buyer_data = Buyer_Mt.objects.values('code_id').last()
            code_id = int(buyer_data['code_id']) + 1 if buyer_data else 1
            buyer_code = f"B-{code_id:04d}"  # Ensure 4 digit formatting

        is_data = Buyer_Mt.objects.filter(buyer_code = buyer_code)

        data ={
            "buyer_name":buyer_name,
            "app_buyer_code": app_buyer_code,
            "currency_code": currency_code,
            "active":active,
        }

        if is_data.exists():
            is_data.update(
                modified_by = Employee.objects.get(empcode = request.session['userid']),
                modified_at = timezone.now(),
                **data)
            messages.warning(request,"Data has been Updated Successfully")
        else:
            Buyer_Mt.objects.create(
                code_id=code_id,
                buyer_code=buyer_code, 
                created_by = Employee.objects.get(empcode = request.session['userid']),
                **data
            )
            messages.success(request,"Data has been Saved Successfully")

        return redirect("BuyerPage")
