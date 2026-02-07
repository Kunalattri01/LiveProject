from django.db import models

class ProcessType(models.Model):
    id = models.AutoField(primary_key=True, db_column='Id')
    code_id = models.IntegerField(db_column="Code_Id")
    process_type_code = models.CharField(max_length=20,db_column="Process_Type_Code",unique=True)
    process_type_name = models.CharField(max_length=50,db_column="Process_Type_Name")
    process_type = models.CharField(max_length=100,db_column="Process_Type",null=True,blank=True)
    seq_no = models.IntegerField(db_column='Seq_No',null=True,blank=True)
    active = models.BooleanField(default=True, db_column="Active")

    class Meta:
        db_table="ProcessType"