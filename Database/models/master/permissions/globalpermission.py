from django.db import models
from Database.models import * 

class GlobalPermissions(models.Model):
    user_id = models.ForeignKey(Employee, on_delete=models.CASCADE , db_column = "User_Id" , to_field = "empcode")
    perm_type = models.CharField(max_length=150 , db_column = "Perm_Type") #yeh v char field hoga isme bss buyer / unit jayega k kiske rights de rhe h buyer ke ya unit ke
    perm_code = models.ForeignKey(PermissionList, on_delete=models.CASCADE , db_column = "Perm_Code" , blank=True , null=True, to_field = "perm_code", related_name="global_perm_code")
    menu_code = models.ForeignKey(Menubar, on_delete=models.CASCADE ,db_column="Menu_Code", blank=True , null=True , to_field = "menu_code", related_name="global_menu_code") 
    buyer_code = models.ForeignKey(Buyer_Mt , on_delete = models.CASCADE , db_column = "Buyer_Code", blank=True , null=True, to_field = "buyer_code", related_name="global_perm_buyer")
    unit_code = models.ForeignKey(Unit, on_delete = models.CASCADE , db_column = "Unit_Code" ,blank=True , null=True, to_field = "unit_code")
    deleted = models.BooleanField(default=False,db_column="Deleted")
    
    class Meta:
        db_table="GlobalPermissions"

    # menu code m foreifgn key lagane k liye PermissionList m menu code unique hona chaiye but