from django.db import models
from Database.models import *

class PermissionList(models.Model):
    # id = models.AutoField(db_column="Id")
    code_id = models.CharField(max_length=100 , db_column ="Code_Id")
    menu_code = models.ForeignKey(Menubar ,on_delete=models.CASCADE, db_column = "Menu_Code" , blank=True, null=True, to_field="menu_code", related_name = "permission_list")
    perm_code = models.CharField(max_length=150 , db_column="Perm_Code",unique=True)
    perm_type = models.CharField(max_length=150 , db_column = "Perm_Type")
    perm_name = models.CharField(max_length=200 , db_column="Perm_Name")
    active = models.BooleanField(default=True,db_column="Active")
    deleted = models.BooleanField(default = False , db_column="Deleted")

    class Meta: 
        db_table = "PermissionList"