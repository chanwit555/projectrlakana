# Generated migration adding contact fields to RepairRequest
from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('repairs', '0002_repairrequest_preferred_date'),
    ]

    operations = [
        migrations.AddField(
            model_name='repairrequest',
            name='contact_name',
            field=models.CharField(max_length=150, blank=True, verbose_name='ชื่อผู้ติดต่อ'),
        ),
        migrations.AddField(
            model_name='repairrequest',
            name='contact_phone',
            field=models.CharField(max_length=50, blank=True, verbose_name='เบอร์โทรศัพท์'),
        ),
        migrations.AddField(
            model_name='repairrequest',
            name='contact_email',
            field=models.EmailField(max_length=254, blank=True, verbose_name='อีเมล'),
        ),
        migrations.AddField(
            model_name='repairrequest',
            name='priority',
            field=models.CharField(choices=[('low','ต่ำ'),('medium','ปานกลาง'),('high','สูง')], default='low', max_length=10, verbose_name='ความสำคัญ'),
        ),
    ]
