from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib.auth.models import User
from django.contrib.auth import login
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.contrib import messages
from django.http import HttpResponse
from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from twilio.rest import Client
import qrcode
import io
import csv
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from .models import Parcel, ParcelHistory, Customer
from .forms import ParcelForm
from .serializers import ParcelSerializer

def send_sms(phone, message):
    try:
        client = Client(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN)
        client.messages.create(
            body=message,
            from_=settings.TWILIO_PHONE,
            to=phone
        )
    except Exception as e:
        print(f'SMS error: {e}')

@login_required
def monthly_report(request):
    # Get month and year from request
    month = int(request.GET.get('month', datetime.date.today().month))
    year  = int(request.GET.get('year',  datetime.date.today().year))

    parcels = Parcel.objects.filter(
        created_at__month=month,
        created_at__year=year
    ).order_by('-created_at')

    # Create PDF
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="report_{year}_{month:02d}.pdf"'

    doc    = SimpleDocTemplate(response, pagesize=A4)
    styles = getSampleStyleSheet()
    story  = []

    # Title
    story.append(Paragraph(f'Monthly Report — {year}/{month:02d}', styles['Title']))
    story.append(Spacer(1, 12))

    # Summary
    total     = parcels.count()
    delivered = parcels.filter(status='delivered').count()
    failed    = parcels.filter(status='failed').count()
    in_transit = parcels.filter(status='in_transit').count()
    pending   = parcels.filter(status='pending').count()

    summary_data = [
        ['Total Parcels', 'Delivered', 'In Transit', 'Pending', 'Failed'],
        [total, delivered, in_transit, pending, failed],
    ]
    summary_table = Table(summary_data, colWidths=[100, 100, 100, 100, 100])
    summary_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E5C9B')),
        ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
        ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('ALIGN',      (0, 0), (-1, -1), 'CENTER'),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 20))

    # Parcel list
    story.append(Paragraph('Parcel Details', styles['Heading2']))
    story.append(Spacer(1, 8))

    data = [['Tracking No.', 'Sender', 'Recipient', 'Status', 'Date']]
    for parcel in parcels:
        data.append([
            parcel.tracking_number,
            parcel.sender_name,
            parcel.recipient_name,
            parcel.get_status_display(),
            parcel.created_at.strftime('%Y/%m/%d'),
        ])

    table = Table(data, colWidths=[100, 100, 100, 80, 80])
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1E5C9B')),
        ('TEXTCOLOR',  (0, 0), (-1, 0), colors.white),
        ('FONTNAME',   (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE',   (0, 0), (-1, -1), 8),
        ('ALIGN',      (0, 0), (-1, -1), 'CENTER'),
        ('GRID',       (0, 0), (-1, -1), 0.5, colors.grey),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f0f4f8')]),
    ]))
    story.append(table)

    doc.build(story)
    return response

def customer_register(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        email    = request.POST.get('email')
        password = request.POST.get('password')

        if User.objects.filter(username=username).exists():
            messages.error(request, 'Username already taken.')
        else:
            user = User.objects.create_user(username=username, email=email, password=password)
            Customer.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Account created successfully!')
            return redirect('customer_dashboard')

    return render(request, 'tracking/customer_register.html')

@login_required
def customer_dashboard(request):
    # Show parcels where recipient email matches customer email
    parcels = Parcel.objects.filter(
        recipient_email=request.user.email
    ).order_by('-created_at')

    return render(request, 'tracking/customer_dashboard.html', {'parcels': parcels})

@login_required
def parcel_qr(request, pk):
    parcel = Parcel.objects.get(pk=pk)
    
    # Generate tracking URL
    tracking_url = request.build_absolute_uri(f'/?tracking={parcel.tracking_number}')
    
    # Generate QR code
    qr = qrcode.QRCode(version=1, box_size=10, border=4)
    qr.add_data(tracking_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color='black', back_color='white')
    
    # Return as image
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    return HttpResponse(buffer, content_type='image/png')

def search(request):
    parcel   = None
    searched = False
    tracking_number = request.POST.get('tracking_number') or request.GET.get('tracking', '')

    if request.method == 'POST' or request.GET.get('tracking'):
        parcel   = Parcel.objects.filter(tracking_number=tracking_number).first()
        searched = True

    return render(request, 'tracking/search.html', {
        'parcel':          parcel,
        'searched':        searched,
        'tracking_number': tracking_number,
        'history':         parcel.history.order_by('-changed_at') if parcel else []
    })

@login_required
def export_csv(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="parcels.csv"'

    writer = csv.writer(response)
    writer.writerow(['Tracking Number', 'Sender', 'Recipient',
                     'Address', 'Email', 'Status', 'Created', 'Updated'])

    for parcel in Parcel.objects.all().order_by('-created_at'):
        writer.writerow([
            parcel.tracking_number,
            parcel.sender_name,
            parcel.recipient_name,
            parcel.recipient_address,
            parcel.recipient_email,
            parcel.get_status_display(),
            parcel.created_at.strftime('%Y/%m/%d %H:%M'),
            parcel.updated_at.strftime('%Y/%m/%d %H:%M'),
        ])

    return response

@login_required
def parcel_add(request):
    form = ParcelForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Parcel added successfully!')
        return redirect('parcel_list')
    return render(request, 'tracking/parcel_form.html', {'form': form, 'title': 'Add New Parcel'})

@api_view(['GET'])
def api_track(request, tracking_number):
    try:
        parcel = Parcel.objects.get(tracking_number=tracking_number)
        serializer = ParcelSerializer(parcel)
        return Response(serializer.data)
    except Parcel.DoesNotExist:
        return Response(
            {'error': 'Parcel not found'},
            status=status.HTTP_404_NOT_FOUND
        )

@api_view(['GET'])
def api_parcel_list(request):
    parcels    = Parcel.objects.all().order_by('-created_at')
    serializer = ParcelSerializer(parcels, many=True)
    return Response(serializer.data)

def is_admin(user):
    return hasattr(user, 'profile') and user.profile.role == 'admin'

@login_required
def parcel_delete(request, pk):
    if not is_admin(request.user):
        return render(request, 'tracking/access_denied.html')
    parcel = Parcel.objects.get(pk=pk)
    if request.method == 'POST':
        parcel.delete()
        return redirect('parcel_list')
    return render(request, 'tracking/parcel_confirm_delete.html', {'parcel': parcel})

def search(request):
    parcel   = None
    searched = False

    if request.method == 'POST':
        number = request.POST.get('tracking_number')
        parcel = Parcel.objects.filter(tracking_number=number).first()
        searched = True

    return render(request, 'tracking/search.html', {
        'parcel':   parcel,
        'searched': searched,
        'history':  parcel.history.order_by('-changed_at') if parcel else []
    })

@login_required
def parcel_list(request):
    parcels = Parcel.objects.all().order_by('-created_at')

    # Filter
    status = request.GET.get('status')
    query  = request.GET.get('q')

    if status:
        parcels = parcels.filter(status=status)
    if query:
        parcels = parcels.filter(
            tracking_number__icontains=query
        ) | parcels.filter(
            recipient_name__icontains=query
        ) | parcels.filter(
            sender_name__icontains=query
        )

    # Pagination (10 per page)
    paginator = Paginator(parcels, 10)
    page      = request.GET.get('page')
    parcels   = paginator.get_page(page)

    return render(request, 'tracking/parcel_list.html', {
        'parcels': parcels,
        'status':  status,
        'query':   query,
    })

@login_required
def dashboard(request):
    total     = Parcel.objects.count()
    pending   = Parcel.objects.filter(status='pending').count()
    in_transit = Parcel.objects.filter(status='in_transit').count()
    delivered = Parcel.objects.filter(status='delivered').count()
    failed    = Parcel.objects.filter(status='failed').count()

    delivery_rate = round((delivered / total * 100), 1) if total > 0 else 0

    # Last 5 recently added parcels
    recent = Parcel.objects.order_by('-created_at')[:5]

    return render(request, 'tracking/dashboard.html', {
        'total':         total,
        'pending':       pending,
        'in_transit':    in_transit,
        'delivered':     delivered,
        'failed':        failed,
        'delivery_rate': delivery_rate,
        'recent':        recent,
    })

@login_required
def parcel_print(request, pk):
    parcel  = Parcel.objects.get(pk=pk)
    history = parcel.history.order_by('-changed_at')
    return render(request, 'tracking/parcel_print.html', {
        'parcel':  parcel,
        'history': history,
    })

@login_required
@login_required
def parcel_edit(request, pk):
    parcel     = Parcel.objects.get(pk=pk)
    old_status = parcel.status
    form       = ParcelForm(request.POST or None, request.FILES or None, instance=parcel)

    if form.is_valid():
        updated = form.save()

        if updated.status != old_status:
            # Save history
            ParcelHistory.objects.create(parcel=updated, status=updated.status)

            # Send email
            if updated.recipient_email:
                send_mail(
                    subject=f'Delivery Update — {updated.tracking_number}',
                    message=f'Dear {updated.recipient_name},\nYour parcel status: {updated.get_status_display()}',
                    from_email=None,
                    recipient_list=[updated.recipient_email],
                    fail_silently=True,
                )

            # Send SMS
            if updated.recipient_phone:
                send_sms(
                    updated.recipient_phone,
                    f'Courier Update: Your parcel {updated.tracking_number} is now {updated.get_status_display()}.'
                )

        messages.success(request, f'Parcel {updated.tracking_number} updated successfully!')
        return redirect('parcel_list')

    return render(request, 'tracking/parcel_form.html', {'form': form, 'title': 'Edit Parcel'})
@login_required
def parcel_delete(request, pk):
    parcel = Parcel.objects.get(pk=pk)
    if request.method == 'POST':
        tracking = parcel.tracking_number
        parcel.delete()
        messages.success(request, f'Parcel {tracking} deleted successfully!')
        return redirect('parcel_list')

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been logged out.')
        return redirect('search')
    return render(request, 'tracking/logout.html')