from django.db import models

class FabricQuality(models.Model):
    id = models.AutoField(primary_key=True,db_column='Id')
    quality_code = models.CharField(max_length=15,db_column="Quality_Code",unique=True)
    code_id = models.IntegerField(db_column='Code_Id')
    quality_name = models.CharField(max_length=100,db_column='Quality_Name')
    is_lining = models.BooleanField(default=False,db_column="Is_Lining")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        unique_together = ('quality_name', 'is_lining')
        db_table = "FabricQuality"