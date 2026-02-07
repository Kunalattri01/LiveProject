from django.db import models

class FabricActivity(models.Model):
    id = models.AutoField(primary_key=True,db_column='Id')
    code_id = models.IntegerField(db_column='Code_Id')
    activity_code = models.CharField(max_length=15,db_column="Activity_Code",unique=True)
    activity_name = models.CharField(max_length=100,db_column='Activity_Name')
    active = models.BooleanField(default=True,db_column="Active")
    seq_no = models.IntegerField(db_column="Seq_No")
    
    class Meta:
        db_table = "FabricActivity"