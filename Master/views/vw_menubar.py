from datetime import datetime
from django.contrib import messages
from django.views import View
from django.shortcuts import redirect,render
from Database.models import *
from UserInterface.views.login import *

class MenubarView(View):
    def get(self,request):

        menubar = Menubar.objects.all()
        menu = Menubar.objects.filter(has_child=True)
        selected_data  = menubar.filter(id = request.GET.get('pk_id')).values('menu_name','position', 'menu_code', 'parent','has_parent','has_child','url').first()

        context = {
            'menu': menu,
            'menubar': menubar,
            'selected_data': selected_data,
            "base_rights" : request.base_rights,
            "show_input_block": True,
            }
        return render(request, 'menubar.html', context)
      
    def post(self,request):
        # if not 'userid' in request.session or 'unit' not in request.session:
        #     messages.warning(request,'Session has been expired.')
        #     return redirect('/')
        position = request.POST.get('position')
        name = request.POST.get('name')
        menu_code = request.POST.get('menu_code')
        # code_id = request.POST.get('code_id')
        has_parent = request.POST.get('has_parent') 
        has_child = request.POST.get('has_child') 
        parent = request.POST.get('parent') 
        url = request.POST.get('url') 
        pk_id = request.POST.get('pk_id')
        print(menu_code)

        if not menu_code:
            last_code = Menubar.objects.values('code_id').last()
            code_id = int(last_code['code_id']) + 1 if last_code else 1
            menu_code = f"MU{code_id:04d}"
            print(menu_code)
        print(menu_code)
        if menu_code and name:
            if pk_id:
                is_data = Menubar.objects.filter(id = pk_id)
                if is_data.exists():
                    is_data.update(
                        position = position,
                        menu_name = name,
                        has_parent = True if has_parent else False ,
                        has_child = True if has_child else False ,
                        parent = Menubar.objects.get(id=parent)if parent else None,
                        url = url if url else '',
                        # modified_on = datetime.now(),
                        # modified_by = HrUserMstr.objects.get(login_id = request.session['userid']),
                    )
                    messages.success(request,'Data is updated successfully.')
            else:
                print(parent)
                Menubar.objects.create(
                    position = position,
                    code_id = code_id,
                    menu_name = name,
                    menu_code = menu_code,
                    has_parent = True if has_parent else False ,
                    has_child = True if has_child else False ,
                    parent = Menubar.objects.get(id=parent)if parent else None,
                    url = url if url else '',
                    # created_on = datetime.now(),
                    # created_by = HrUserMstr.objects.get(login_id = request.session['userid']),
                )
                messages.success(request,'Data is saved successfully.')

        return redirect('MenubarPage')