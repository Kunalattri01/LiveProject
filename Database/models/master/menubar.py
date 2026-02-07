from django.db import models

class Menubar(models.Model):
    position = models.IntegerField(db_column = 'Position',null=True, blank=True)
    menu_name = models.CharField(max_length = 100,db_column= 'MenuName')
    menu_code = models.CharField(max_length = 100 , db_column = 'MenuCode',unique=True)
    code_id = models.IntegerField(db_column="CodeId")
    has_parent = models.BooleanField(default = False,db_column='HasParent')
    has_child = models.BooleanField(default = False,db_column = 'HasChild')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True ,db_column="Parent")
    url = models.CharField(max_length = 100,db_column="Url",blank=True, null=True)
    active = models.BooleanField(default=True,db_column="Active")
    
    class Meta:
        db_table = 'Menubar'

    def _str_(self):
        return self.menu_name
    
    def get_children(self):
        return Menubar.objects.filter(parent=self)