from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class StateView(View):
    def get(self,request):

        country_codes = Country.objects.values('country_code','auto_country_code').order_by()
        state_data = State.objects.all()
        selected_data = State.objects.filter(auto_state_code = request.GET.get('auto_state_code')).first()

        context = {
            "state_data": state_data,
            "selected_data": selected_data,
            "base_rights" : request.base_rights,
            "country_codes": country_codes,
            "show_input_block": True,
        }

        return render(request,"state.html", context)

    def post(self,request):

        auto_state_code = request.POST.get("auto_state_code")
        state_code = request.POST.get("state_code")
        state_name = request.POST.get("state_name")
        auto_country_code = request.POST.get("auto_country_code")
        apps_state_code = request.POST.get("app_state_code")
        active = request.POST.get("active")
        # code_id = request.POST.get("code_id")

        # id = models.AutoField(primary_key=True,db_column="Id")
        # code_id = models.IntegerField(db_column="Code_Id")
        # auto_state_code = models.CharField(max_length=50 , db_column = "Auto_State_Code", unique=True)
        # auto_country_code = models.ForeignKey(Country , on_delete = models.CASCADE, db_column = "Auto_Country_Code" , to_field = "auto_country_code")
        # state_code = models.CharField(max_length=15,db_column="State_Code",unique=True)
        # state_name = models.CharField(max_length=100,db_column='State_Name')
        # apps_state_code = models.CharField(max_length=100,db_column='Apps_State_Code',blank= True, null = True,)
        # active = models.BooleanField(default=True,db_column="Active")

        if not auto_state_code:
            last_code_id = State.objects.values("code_id").last()
            code_id = int(last_code_id["code_id"])+ 1 if last_code_id else 1
            auto_state_code = f"State-{code_id}"

        is_data = State.objects.filter(auto_state_code = auto_state_code)

        data = {
            "state_code":state_code,
            "state_name": state_name,
            "auto_country_code": Country.objects.get(auto_country_code = auto_country_code),
            "active": active,
            "apps_state_code":apps_state_code,
        }
        if is_data.exists():
             is_data.update(**data)
        else:
            State.objects.create(code_id=code_id,auto_state_code=auto_state_code,**data)

        return redirect("StatePage")