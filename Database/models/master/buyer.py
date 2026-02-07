from django.db import models
from Database.models import *

class Buyer_Mt(models.Model):
    id = models.AutoField(primary_key=True , db_column= "Id")
    buyer_code = models.CharField(max_length=15,db_column="Buyer_Code",unique = True)
    code_id = models.IntegerField(db_column="Code_Id")
    buyer_name = models.CharField(max_length=100,db_column="Buyer_Name")
    app_buyer_code = models.CharField(max_length=100,db_column="App_Buyer_Code",unique=True)
    currency_code = models.CharField(max_length=50,db_column="Currecy_code")
    created_at = models.DateTimeField(auto_now_add=True,db_column="Created_At")
    created_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Created_By", to_field="empcode")
    modified_at = models.DateTimeField(db_column="Modified_At",null=True,blank=True)
    modified_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Modified_By", to_field="empcode",null=True,blank=True,related_name="modifying_person")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "Buyer_Mt"