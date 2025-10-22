from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from accounts.models import User
from .forms_owner_email import OwnerEmailForm

@login_required
def owner_email_edit(request):
    # Only owners may edit the owner's email via this form.
    if not getattr(request.user, 'is_owner', False):
        messages.error(request, 'คุณไม่มีสิทธิ์แก้ไขอีเมลเจ้าของหอพัก')
        return redirect('notifications')

    user = request.user
    if request.method == 'POST':
        form = OwnerEmailForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'บันทึกอีเมลเรียบร้อยแล้ว')
            return redirect('notifications')
    else:
        form = OwnerEmailForm(instance=user)
    return render(request, 'rooms/owner_email_edit.html', {'form': form})
