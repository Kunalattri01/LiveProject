from django.shortcuts import render, redirect
from django.views import View
from Database.models import *

class CertificateView(View):
    def get(self, request):

        certificate_data = Certificate.objects.all()
        selected_data = Certificate.objects.filter(certificate_code = request.GET.get('certificate_code')).first()
        context = {
            "certificate_data": certificate_data,
            "selected_data" : selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
        }
        return render(request, "certificates.html",context)

    def post(self, request):
        
        certificate_type = request.POST.get("certificate_type")
        certificate_name = request.POST.get("certificate_name")
        certificate_code = request.POST.get("certificate_code")
        active = request.POST.get("active")

        if not certificate_code:
            last_certificate = Certificate.objects.values('codeid').last()
            code_id = int(last_certificate['codeid']) + 1 if last_certificate else 1
            certificate_code = f"Cert-{code_id:04d}"
        
        is_data = Certificate.objects.filter(certificate_code = certificate_code)
        data = {
            "certificate_type" : certificate_type,
            "certificate_name" : certificate_name,
            "active":active,
        }
        if is_data.exists():
            is_data.update(**data)
        else:
            Certificate.objects.create(
                codeid=code_id,
                certificate_code=certificate_code, **data
            )
        
        return redirect("certificatesPage")