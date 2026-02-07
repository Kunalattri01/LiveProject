from django.db import models

class FabricType(models.Model):
    id = models.AutoField(primary_key=True, db_column="Id")
    code_id = models.CharField(max_length=150,unique=True,db_column="Code_Id")
    fabric_type_code = models.CharField(max_length=150,db_column="Fabric_Type_Code",unique = True)
    fabric_type_name = models.CharField(max_length=150,db_column="Fabric_Type_Name")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "FabricType"