from django.views import View
from django.shortcuts import render , redirect
from Database.models import *

class CurrencyTypeView(View):
    def get(self,request):

        currency_data = Currency.objects.all()
        selected_data = Currency.objects.filter(auto_currency_code = request.GET.get('auto_currency_code')).first()
        context ={
            "base_rights" : request.base_rights,
            "currency_data":currency_data,
            "selected_data":selected_data,
            "show_input_block": True,
        }
        return render(request,"currencytype.html",context)

    def post(self,request):

        currency_code = request.POST.get("currency_code")
        auto_currency_code = request.POST.get("auto_currency_code")
        currency_name = request.POST.get("currency_name")
        active = request.POST.get("active")

        if not auto_currency_code:
            last_code = Currency.objects.values("code_id").last()
            code_id = int(last_code['code_id'])+1 if last_code else 1
            auto_currency_code = f"Currency-{code_id}"
        print(currency_code , currency_name , active , auto_currency_code) 

        data = {
            "currency_code":currency_code,
            # "auto_currency_code":auto_currency_code,
            "currency_name":currency_name,
            "active": active,
        }
        is_data = Currency.objects.filter(auto_currency_code = auto_currency_code)

        if is_data.exists():
            is_data.update(**data)
        else:
            Currency.objects.create(auto_currency_code=auto_currency_code,code_id = code_id , **data)   
        return redirect("CurrencyTypePage")