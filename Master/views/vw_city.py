from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class CityView(View):
    def get(self,request):

        country_codes = Country.objects.values("auto_country_code","country_name")
        state_codes = State.objects.values("auto_state_code","state_name")


        city_data = City.objects.all()
        selected_data = City.objects.filter(city_code = request.GET.get('city_code')).first()

        context = {
            "city_data": city_data,
            "base_rights" : request.base_rights,
            "selected_data": selected_data,
            "country_codes":country_codes,
            "state_codes": state_codes,
            "show_input_block": True,
        }
        return render(request,"city.html",context)

    def post(self,request):

        # id = models.AutoField(primary_key=True,db_column="Id")
        # code_id = models.IntegerField(db_column='Code_Id')
        # city_code = models.CharField(max_length=15,db_column="City_Code",unique=True)
        # city_name = models.CharField(max_length=100,db_column='City_Name')
        # state_code = models.ForeignKey(State,on_delete=models.CASCADE,db_column="State_Code",to_field="auto_state_code")
        # country_code = models.ForeignKey(Country, on_delete = models.CASCADE , db_column = "Country_Code" , to_field="auto_country_code")
        # apps_city_code = models.CharField(max_length=100,db_column='Apps_City_Code',blank= True, null = True,)
        # active = models.BooleanField(default=True,db_column="Active")

        city_code = request.POST.get("city_code")
        city_name = request.POST.get("city_name")
        auto_state_code = request.POST.get("state_code")
        auto_country_code = request.POST.get("country_code")
        apps_city_code = request.POST.get("app_city_code")
        active = request.POST.get("active")

        if not city_code:
            last_code_id = City.objects.values("code_id").last()
            code_id= int(last_code_id['code_id'])+1 if last_code_id else 1
            city_code = f"City-{code_id}"

        data= {
            "city_name": city_name,
            "state_code": State.objects.get(auto_state_code = auto_state_code),
            "country_code": Country.objects.get(auto_country_code = auto_country_code),
            "apps_city_code": apps_city_code,
            "active": active,
        }

        is_data = City.objects.filter(city_code = city_code)
        
        if is_data.exists():
            is_data.update(**data)
        else:
            City.objects.create(code_id=code_id,city_code=city_code,**data)
        
        return redirect("CityPage")