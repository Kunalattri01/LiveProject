from django.db import models
from Database.models import *

class SubDepartment(models.Model):

    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column="Code_Id")
    sub_dept_code = models.CharField(max_length=150,db_column="Sub_Dept_Code",unique=True)
    dept_code = models.ForeignKey(Department, on_delete=models.CASCADE , db_column="Dept_Code", to_field="dept_code")
    sub_dept_name = models.CharField(max_length=150,db_column="Sub_Dept_Name")
    active = models.BooleanField(default=True, db_column="Active")
    
    class Meta:
        db_table = "SubDepartment"