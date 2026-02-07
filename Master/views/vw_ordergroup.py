from django.views import View
from django.shortcuts import render , redirect 
from Database.models import *

class OrderGroupView(View):
    def get(self,request):

        order_group_data = OrderGroup.objects.all()
        selected_data = OrderGroup.objects.filter(order_group_code= request.GET.get('order_group_code')).first()

        context = {
                    "base_rights" : request.base_rights,
                    "order_group_data": order_group_data, 
                    "selected_data": selected_data,
                    "show_input_block": True,
                }
        return render(request,"ordergroup.html",context)

    def post(Self,request):

        order_group_name = request.POST.get("order_group_name")
        order_group_code = request.POST.get("order_group_code")
        active = request.POST.get('active')

        if not order_group_code:
            last_group_code = OrderGroup.objects.values("code_id").last()
            code_id = int(last_group_code["code_id"]) + 1 if last_group_code else 1
            order_group_code = f"OrdGrp/{code_id:04d}"

        is_data = OrderGroup.objects.filter(order_group_code = order_group_code)

        data = {
            "order_group_name" : order_group_name,
            "active": active
        }

        if is_data.exists():
            is_data.update(**data)
        else:
            OrderGroup.objects.create(code_id=code_id,order_group_code=order_group_code,**data)

        return redirect("OrderGroupPage")