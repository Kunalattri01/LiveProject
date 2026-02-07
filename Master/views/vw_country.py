from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class CountryView(View):
    def get(self,request):

        country_data = Country.objects.all()
        selected_data = Country.objects.filter(auto_country_code = request.GET.get('auto_country_code')).first()

        context = {
            "country_data": country_data,
            "selected_data": selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }

        return render(request,"country.html",context)

    def post(self,request):

        country_code = request.POST.get("country_code")
        country_name = request.POST.get("country_name")
        auto_country_code = request.POST.get("auto_country_code")
        apps_country_code = request.POST.get("apps_country_code")
        active = request.POST.get("active")

        if not auto_country_code:
            last_code_id = Country.objects.values('code_id').last()
            code_id = int(last_code_id['code_id']) + 1 if last_code_id else 1
            auto_country_code = f"Country-{code_id}"

        data = {
            "country_name": country_name,
            "country_code": country_code,
            "apps_country_code": apps_country_code,
            "active": active,
        }
        is_data = Country.objects.filter(auto_country_code = auto_country_code)

        if is_data.exists():
            is_data.update(**data)
        else:
            Country.objects.create(auto_country_code=auto_country_code,code_id = code_id , **data)
            
        return redirect("CountryPage")


# ek kaam kr country_code m toh auto generated save krade or ek column alag se bna de apps_country_code k naam se usme yeh save krade
# same state or city m v krde toh state aur city mai autogenerate ki forign key alagaun na like country_cdoe is autogeneraated
#  lia toh h thkk h kuch krne ki jrut nhi h bss jo code h like country_code, state_code, city_code isse auto krde or ek extra column add krde 3o m apps_country_code, apps_state_code, apps_city_code
# usme yeh vlaue  aa jaygi label kya dalaun apps_country krk
# ok?okay 
#   sun sir ko pta h na k tu iss field ko auto kr rha h khi fir baad m bole k kise puch k kia toh fir apps_country ko kr de puch ke
# kon puchega? main hn puch le 
# sir ko boluiio k sir hmne sb m yeh trika leke chl rhe h issme v vhi thik rhega agr apko apps_country state, city map krne h toh uske lia m ek or column de deta hu jese baki sb me dia h apps_country, 
# apps_state krk iss trha se baat krk dekh ...smjha? haan baat kr or mujhe btaio k kya bol rhe h or agrkuch bole toh bol dio k maine jiji se v
#  ruk
        
        