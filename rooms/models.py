from django.db import models
from accounts.models import User


class Room(models.Model):
    number = models.CharField(max_length=10, unique=True, verbose_name="เลขห้อง")
    size = models.CharField(max_length=50, verbose_name="ขนาด (ตร.ม.)")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="ราคาต่อเดือน")
    deposit = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="ค่าประกัน", default=0)
    is_available = models.BooleanField(default=True, verbose_name="ว่าง")
    facilities = models.TextField(verbose_name="สิ่งอำนวยความสะดวก")
    image = models.ImageField(upload_to='room_images/', blank=True, null=True, verbose_name="รูปห้องหลัก")
    details = models.TextField(blank=True, verbose_name="รายละเอียดเพิ่มเติม")
    expected_move_out = models.DateField(blank=True, null=True, verbose_name="วันที่แจ้งออก")
    owner = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='owned_rooms', verbose_name="เจ้าของห้อง"
    )

    def __str__(self):
        return f"ห้อง {self.number}"

    class Meta:
        verbose_name = "ห้องพัก"
        verbose_name_plural = "ห้องพักทั้งหมด"


class RoomImage(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='room_images', verbose_name='รูปภาพของห้อง')
    image = models.ImageField(upload_to='room_images/', verbose_name='รูปห้อง')
    caption = models.CharField(max_length=255, blank=True, verbose_name='คำอธิบาย')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"รูปห้อง {self.room.number} (ID: {self.id})"

    class Meta:
        verbose_name = "รูปภาพห้อง"
        verbose_name_plural = "รูปภาพห้องทั้งหมด"


class MoveOutRequest(models.Model):
    tenant = models.ForeignKey(User, on_delete=models.CASCADE, related_name='moveout_requests', verbose_name='ผู้เช่า')
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='moveout_requests', verbose_name='ห้อง')
    requested_date = models.DateField(verbose_name='วันที่ต้องการย้ายออก')
    clean_or_pay = models.BooleanField(default=True, verbose_name='ทำความสะอาด (ถ้าไม่ทำจะจ่าย 500 บาท)')
    created_at = models.DateTimeField(auto_now_add=True)
    is_processed = models.BooleanField(default=False, verbose_name='เจ้าของอนุมัติ/ดำเนินการแล้ว')

    def __str__(self):
        return f"{self.tenant} ขอแจ้งย้ายออกจากห้อง {self.room.number}"

    class Meta:
        verbose_name = "คำขอย้ายออก"
        verbose_name_plural = "คำขอย้ายออกทั้งหมด"


class Booking(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings', verbose_name="ผู้จอง")
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='bookings', verbose_name="ห้องที่จอง")
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="ยอดเงิน")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="เวลาสร้าง")
    is_paid = models.BooleanField(default=False, verbose_name='ชำระเงินแล้ว')
    payment_proof = models.ImageField(upload_to='payment_proofs/', blank=True, null=True, verbose_name='หลักฐานการโอน')
    paid_at = models.DateTimeField(blank=True, null=True, verbose_name='เวลาชำระ')
    owner_approved = models.BooleanField(default=False, verbose_name='เจ้าของอนุมัติ')
    owner_approved_at = models.DateTimeField(blank=True, null=True, verbose_name='เวลาเจ้าของอนุมัติ')
    is_confirmed = models.BooleanField(default=False, verbose_name="ยืนยันการจองแล้ว")

    def __str__(self):
        return f"{self.user} - {self.room.number} ({'ยืนยันแล้ว' if self.is_confirmed else 'รอการยืนยัน'})"

    class Meta:
        verbose_name = "การจอง"
        verbose_name_plural = "การจองทั้งหมด"


class Notification(models.Model):
    """Simple notification model for owners and tenants."""
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    # who created/sent this notification (nullable). Set to null if creator is deleted.
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, related_name='sent_notifications', null=True, blank=True)
    title = models.CharField(max_length=200)
    message = models.TextField()
    url = models.CharField(max_length=400, blank=True, null=True)
    is_read = models.BooleanField(default=False)
    # When True the notification should be hidden from the recipient's inbox
    # (soft-delete). Data remains in DB for auditing.
    hidden = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification to {self.recipient} - {self.title}"

    class Meta:
        verbose_name = "การแจ้งเตือน"
        verbose_name_plural = "การแจ้งเตือนทั้งหมด"
