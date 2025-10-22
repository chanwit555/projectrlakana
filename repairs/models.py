from django.db import models
from accounts.models import User
from rooms.models import Room

class RepairRequest(models.Model):
	STATUS_CHOICES = [
		('pending', 'รอการดำเนินการ'),
		('in_progress', 'กำลังดำเนินการ'),
		('completed', 'เสร็จสิ้น'),
	]
	tenant = models.ForeignKey(User, on_delete=models.CASCADE)
	room = models.ForeignKey(Room, on_delete=models.CASCADE)
	description = models.TextField(verbose_name="รายละเอียดปัญหา")
	status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
	created_at = models.DateTimeField(auto_now_add=True)
	updated_at = models.DateTimeField(auto_now=True)

	# Optional: preferred date for repair (customer can choose)
	preferred_date = models.DateField(blank=True, null=True, verbose_name='วันที่ต้องการให้ซ่อม')
	# Contact information captured at time of request
	contact_name = models.CharField(max_length=150, blank=True, verbose_name='ชื่อผู้ติดต่อ')
	contact_phone = models.CharField(max_length=50, blank=True, verbose_name='เบอร์โทรศัพท์')
	contact_email = models.EmailField(blank=True, verbose_name='อีเมล')
	PRIORITY_CHOICES = [
		('low', 'ต่ำ'),
		('medium', 'ปานกลาง'),
		('high', 'สูง'),
	]
	priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='low', verbose_name='ความสำคัญ')

	def __str__(self):
		return f"แจ้งซ่อมห้อง {self.room.number} โดย {self.tenant.username}"


class RepairImage(models.Model):
	"""เก็บรูปภาพที่แนบมากับคำขอแจ้งซ่อมแต่ละรายการ"""
	repair_request = models.ForeignKey(RepairRequest, related_name='images', on_delete=models.CASCADE)
	image = models.ImageField(upload_to='repairs/%Y/%m/%d/')
	caption = models.CharField(max_length=255, blank=True)

	created_at = models.DateTimeField(auto_now_add=True)

	def __str__(self):
		return f"รูปสำหรับ {self.repair_request} ({self.id})"
