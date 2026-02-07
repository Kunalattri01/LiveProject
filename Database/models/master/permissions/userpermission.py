from django.db import models
from Database.models import *

class UserPermissions(models.Model):
    # id = models.AutoField(db_column="Id")
    user_id = models.ForeignKey(Employee , on_delete=models.CASCADE , db_column="Used_Id", to_field = "empcode" , related_name="user_login_id")
    menu_code = models.ForeignKey(Menubar , on_delete=models.CASCADE , db_column="Menu_Code" , to_field = "menu_code", related_name="user_permissions")
    perm_type = models.CharField(max_length=150 , db_column = "Perm_Type")
    perm_code = models.ForeignKey(PermissionList , on_delete=models.CASCADE , db_column = "Perm_Code", to_field = "perm_code", related_name="perm_code_info")

    created_at = models.DateField(db_column="Created_At", auto_now_add = True)
    created_by = models.ForeignKey(Employee , on_delete=models.CASCADE , db_column="Created_By" , to_field="empcode" , related_name='user_permission_created')
    update_at = models.DateField(db_column="Update_At",blank=True,null=True)
    update_by = models.ForeignKey(Employee , on_delete=models.CASCADE , db_column = "Update_By" , to_field="empcode" , related_name='user_persmission_updated',blank=True,null=True)
    deleted = models.BooleanField(default=False,db_column="Deleted")
    
    class Meta:
        db_table="UserPermissions"