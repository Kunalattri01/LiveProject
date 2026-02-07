from django.db import models

class Certificate(models.Model):
    id = models.AutoField(primary_key=True,db_column='Id')
    certificate_code = models.CharField(max_length=15,db_column="Certificate_Code",unique=True)
    codeid = models.IntegerField(db_column='CodeId')
    certificate_name = models.CharField(max_length=100,db_column='Certificate_Name')
    certificate_type = models.CharField(max_length=100,db_column="Certificate_Type")
    active = models.BooleanField(default=True,db_column="Active")

    class Meta:
        db_table = "Certificate"
