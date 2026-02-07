from django.db import models

class Department(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    code_id = models.IntegerField(db_column='Code_Id')
    dept_code = models.CharField(max_length=15,db_column="Dept_Code",unique=True)
    dept_name = models.CharField(max_length=100,db_column='Dept_Name')
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "Department"