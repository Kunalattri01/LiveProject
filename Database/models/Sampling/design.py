from django.db import models
from Database.models import Employee , Buyer_Mt ,OrderGroup
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

class Design(models.Model):
    
    id = models.AutoField(primary_key=True,db_column='Id')
    code_id = models.IntegerField(db_column='Code_Id')
    dev_code = models.CharField(max_length=100, db_column="Dev_Code",unique = True)
    booking_type = models.CharField(db_column="Booking_Type",max_length=30)
    
    buyer_code = models.ForeignKey(Buyer_Mt, on_delete=models.CASCADE, db_column="Buyer_Code",to_field="buyer_code",db_index=True,null=True,blank=True)
    existing_style =models.CharField(max_length=70,db_column="Existing_Style",null=True,blank=True)
    style_no = models.CharField(max_length=70,db_column="Style_No")
    
    shell_fab_qlty = models.TextField(blank=True, null=True,db_column='Shell_Fab_Qlty')
    lining_fab_qlty = models.TextField(blank=True, null=True,db_column='Lining_Fab_Qlty')
    quantity = models.IntegerField(db_column="Quantity", default=0)
    
    program_rcv_date = models.DateField(db_column="Program_Rcv_Date",blank=True, null=True)
    buyer_comment = models.TextField(db_column="Buyer_Comment",blank=True, null=True)
    
    # kfad
    rcv_pic = models.ImageField(upload_to="design/received_pics/", db_column="Rcv_Pic",blank=True, null=True)
    rcv_pic2 = models.ImageField(upload_to="design/received_pics/", db_column="Rcv_Pic2",blank=True, null=True)
    rcv_pic3 = models.ImageField(upload_to="design/received_pics/", db_column="Rcv_Pic3",blank=True, null=True)
    rcv_pic4 = models.ImageField(upload_to="design/received_pics/", db_column="Rcv_Pic4",blank=True, null=True)
    rcv_pic5 = models.ImageField(upload_to="design/received_pics/", db_column="Rcv_Pic5",blank=True, null=True)
    
    ready_target_date =  models.DateField(db_column="Ready_Target_Date",blank=True, null=True)
    ready_date = models.DateField(db_column="Ready_Date",blank=True, null=True)
    courier_date = models.DateField(db_column="Courier_Date",blank=True, null=True)
    tracking_no = models.CharField(max_length=50,db_column="Tracking_No",blank=True, null=True)
    ishman_comment = models.TextField(db_column="Ishman_Comment",blank=True, null=True)
    remark = models.TextField(db_column="Remark",blank=True, null=True)
    final_garment_pic = models.ImageField(upload_to="design/final_garment_pics/",db_column="Final_Garment_Pic",blank=True, null=True)
    designer = models.TextField(blank=True,db_column="Designers",null=True)
    entry_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Entry_By", to_field="empcode", related_name="entry_by_emp")
    entry_date = models.DateTimeField(db_column="Entry_Date", auto_now_add = True,db_index=True)   
    updated_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="updated_by", to_field="empcode",null=True,blank=True, related_name="updated_by_emp")
    update_date = models.DateTimeField(db_column="update_date",null=True,blank=True)
    cancel_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Cancel_by", to_field="empcode",null=True,blank=True, related_name="cancelling_emp")
    cancel_date = models.DateTimeField(db_column="Cancel_date",null=True,blank=True)
    target_submission_date =  models.DateField(db_column="Target_Submission_Date",null=True,blank=True)
    is_deleted = models.BooleanField(default=0,db_column="Is_Deleted")
    delete_remark = models.CharField(max_length=150,db_column="Delete_Remark",null=True,blank=True)
    design_type = models.CharField(max_length=50,db_column='Design_Type',null=True,blank=True)
    order_grp = models.ForeignKey(OrderGroup,on_delete=models.CASCADE,db_column='Order_Group',null=True,blank=True,to_field="order_group_code")
    courier_target_date =  models.DateField(db_column="Courier_Target_Date",null=True,blank=True)
    merchant_name = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Merchant_Name",to_field='empcode',related_name='design_ref_merchant',null=True,blank=True)
    
    is_selected = models.BooleanField(default=0,db_column='Is_Selected')
    selection_date = models.DateField(db_column="selection_Date",null=True,blank=True)
    
    process_type = models.TextField(blank=True, null=True,db_column="Process_Type")
    
    send_date = models.DateField(db_column="Send_Date",blank=True, null=True)
    rcv_date = models.DateField(db_column="Rcv_Date",blank=True, null=True)
    panel_code = models.CharField(max_length=75,db_column='Panel_Code',null=True,blank=True)
    cloth_source = models.CharField(max_length=75,db_column='Cloth_Source',null=True,blank=True)
    
    has_counter = models.BooleanField(db_column="Has_Counter",default=0)
    
    class Meta:
        db_table = "Design_Dt"
        
    def clean(self):
        # Validate program_rcv_date < target_submission_date
        if self.target_submission_date and self.program_rcv_date >= self.target_submission_date:
            raise ValidationError(
                _("Program receive date must be less than Buyer submission date.")
            )

        # Validate program_rcv_date < ready_target_date
        if self.ready_target_date and self.program_rcv_date >= self.ready_target_date:
            raise ValidationError(
                _("Ready target date Must be later than receive date.")
            )

        # Validate program_rcv_date < ready_date
        if self.ready_date and self.program_rcv_date >= self.ready_date:
            raise ValidationError(
                _("Ready date must be later than receive date.")
            )

        # Validate courier_date >= ready_date
        if self.ready_date and self.courier_date and self.courier_date < self.ready_date:
            raise ValidationError(
                _("Courier date must be greater than or equal to ready date.")
            )
        
        # if self.target_submission_date and self.ready_target_date > self.target_submission_date:
        #     raise ValidationError(
        #         _("Ready target date must be less than Target submission date.")
        #     )


    def save(self, *args, **kwargs):
        self.full_clean()  # Call full_clean to trigger validation
        super().save(*args, **kwargs)  # Call the original save method

class DesignComment(models.Model):
    dev_code = models.ForeignKey(Design,on_delete=models.CASCADE,db_column="Dev_Code",to_field='dev_code')
    comment_Date = models.DateField(db_column="Conmment_Date",auto_now_add=True)
    buyer_comment = models.TextField(db_column="Buyer_Comment")
    ishman_comment = models.TextField(db_column="Ishman_Comment")
    remark = models.TextField(db_column="Remark")
    comment_by = models.ForeignKey(Employee, on_delete=models.CASCADE, db_column="Comment_By", to_field="empcode", related_name="comment_by_emp")
    
    class Meta:
        db_table = "Design_Comment"
        
        
class DesingProcess(models.Model):
    id = models.AutoField(primary_key=True,db_column="Id")
    dev_code = models.ForeignKey(Design,on_delete=models.CASCADE,db_column="Dev_Code",to_field='dev_code', related_name="design_process")
    send_date = models.DateField(db_column="Send_Date",blank=True, null=True)
    rcv_date = models.DateField(db_column="Rcv_Date",blank=True, null=True)
    process_type = models.TextField(blank=True, null=True,db_column="Process_Type")

    class Meta:
        db_table = "Design_Process"
    