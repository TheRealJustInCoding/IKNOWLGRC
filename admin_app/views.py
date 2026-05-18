from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from functools import wraps  # Needed for decorator
from admin_app.models import Admin, Staff, Document, Event, EventLog, DocumentLog
from admin_app.forms import AddStaffForm, DocumentForm
from auth_app.models import User, TokenURL
import secrets, json, datetime
from django.urls import reverse
from django.core.mail import send_mail
from django.http import HttpResponse, JsonResponse
from admin_app.utils import extract_text_from_pdf, extract_text_from_docx, extract_important_info, extract_text_and_tables_from_pdf, extract_text_and_tables_from_docx, get_public_impact_analysis_groq
from django.core.serializers.json import DjangoJSONEncoder
from django.db.models import Count
from django.views.decorators.csrf import csrf_exempt
from django.utils.dateparse import parse_datetime
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from django.utils.timezone import localtime
from django.db.models import F, Q

# Just for Simulation
import os

def role_required(allowed_roles=[]):
    """
    Decorator to restrict access based on user roles.

    Usage:
        @role_required(['admin'])
        @role_required(['user', 'admin'])
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required  # Ensures only logged-in users can proceed
        def wrapper(request, *args, **kwargs):
            if request.user.is_superuser:  # Allow Django superusers
                return view_func(request, *args, **kwargs)


            user_role = request.session.get('user_role', None)  # Get role from session

            if user_role in allowed_roles:
                return view_func(request, *args, **kwargs)

            messages.error(request, "You are not authorized to access this page.")
            return redirect('/login')  # Or redirect to a custom unauthorized page

        return wrapper
    return decorator

def get_admin_data_or_redirect(request):
    try:
        return Admin.objects.get(user_account=request.user)
    except Admin.DoesNotExist:
        print(f"User role: {request.session.get('user_role')} User: {request.user.email}")
        return None

# @login_required
# @role_required(['admin'])
# def admin_home(request, token):
#     admin_data = get_admin_data_or_redirect(request)

#     context = {
#         "title": "Admin Dashboard",
#         "user": request.user,
#         "admin_data": admin_data,
#         "token": token,
#     }
#     return render(request, "home_admin.html", context)


@login_required
@role_required(['admin'])
def admin_home(request, token):
    admin_data = get_admin_data_or_redirect(request)
    
    # --- Staff by Sex ---
    sex_qs = Staff.objects.values('sex').annotate(count=Count('sex'))
    sex_labels = [s['sex'] for s in sex_qs]
    sex_counts = [s['count'] for s in sex_qs]

    # --- Staff by Civil Status ---
    civil_qs = Staff.objects.values('civil_status').annotate(count=Count('civil_status'))
    civil_labels = [c['civil_status'] for c in civil_qs]
    civil_counts = [c['count'] for c in civil_qs]

    # --- Documents by Category ---
    doc_qs = Document.objects.values('category').annotate(count=Count('category'))
    doc_labels = [d['category'].capitalize() for d in doc_qs]   # make it pretty
    doc_counts = [d['count'] for d in doc_qs]

    events = Event.objects.filter(is_archived=False).order_by("-start")[:20]

    context = {
        # Convert to JSON for JS safe parsing
        "sex_labels": json.dumps(sex_labels),
        "sex_counts": json.dumps(sex_counts),
        "civil_labels": json.dumps(civil_labels),
        "civil_counts": json.dumps(civil_counts),
        "doc_labels": json.dumps(doc_labels),
        "doc_counts": json.dumps(doc_counts),

        'active_page': 'admin_home',
        "title": "Admin Dashboard",
        "user": request.user,
        "admin_data": admin_data,
        "token": token,
        "can_edit_calendar": request.user.role == "admin",  # 👈 add this
        "events": events,   # 👈 ADD THIS
    }
    return render(request, "dashboard.html", context)

@login_required
def events_list(request):
    events = Event.objects.filter(is_archived=False)  # 👈 skip archived
    data = []
    for e in events:
        start = e.start
        end = e.end

        # Ensure multi-day events are inclusive (FullCalendar's end is exclusive) # "title": f"{e.title} ({e.venue})" if e.venue else e.title,

        if end and (end.date() > start.date()):
            end = end + timezone.timedelta(days=1)

        data.append({
            "id": e.id,
            "title": e.title,
            "start": start.isoformat(),
            "end": end.isoformat() if end else None,
            "allDay": False if e.start.time() != datetime.time(0, 0) else True,  # 👈 dynamic
            "extendedProps": {
                "venue": e.venue,
                "type": e.type,
                "created_by": f"{getattr(e.created_by, 'first_name', '')} {getattr(e.created_by, 'last_name', '')}".strip() 
                            or getattr(e.created_by, 'email', 'Unknown'),
                "is_public": e.is_public,
                "start_time": start.strftime("%H:%M") if start else None,
                "end_time": end.strftime("%H:%M") if end else None,
            },
            "borderColor": (
                "#5AC8BE" if e.type == "meeting"
                else "#FF9F40" if e.type == "training"
                else "#9966FF" if e.type == "workshop"
                else "#FF0000" if e.type == "holiday"
                else "#4BC0C0"
            ),
            "backgroundColor": "#FFFFFF",
            "textColor": "#000000",
        })
    return JsonResponse(data, safe=False)

# --- Add Event ---
@csrf_exempt
@require_http_methods(["POST"])
@login_required
def add_event(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        start = parse_datetime(data.get("start"))
        end = parse_datetime(data.get("end")) if data.get("end") else None

        if end and end < start:
            return JsonResponse({"status": "error", "message": "End date cannot be before start date."}, status=400)

        if start and timezone.is_naive(start):
            start = timezone.make_aware(start)
        if end and timezone.is_naive(end):
            end = timezone.make_aware(end)

        event = Event.objects.create(
            title=data.get("title"),
            start=start,
            end=end,
            venue=data.get("venue") or "",
            type=data.get("type", "other"),
            is_public=data.get("is_public", True),
            created_by=request.user,
        )

        return JsonResponse({"status": "ok", "id": event.id})
    except Exception as e:
        return JsonResponse({"status": "error", "message": str(e)}, status=400)

# Event Detail
@login_required
def event_detail(request, event_id):
    try:
        e = Event.objects.get(id=event_id, is_archived=False)
        return JsonResponse({
            "id": e.id,
            "title": e.title,
            "type": e.type,
            "venue": e.venue,
            "start": e.start.isoformat(),
            "end": e.end.isoformat() if e.end else None,
            "is_public": e.is_public,
        })
    except Event.DoesNotExist:
        return JsonResponse({"status":"error","message":"Event not found."}, status=404)

# Edit Event
@login_required
@role_required(['admin'])
@require_http_methods(["GET","POST"])
def edit_event(request, event_id):
    try:
        event = Event.objects.get(pk=event_id, is_archived=False)
        if request.method=="GET":
            return JsonResponse({
                "id": event.id,
                "title": event.title,
                "type": event.type,
                "venue": event.venue,
                "start": event.start.isoformat(),
                "end": event.end.isoformat() if event.end else None,
                "is_public": event.is_public
            })
        # POST request
        data = json.loads(request.body.decode("utf-8"))
        event.title = data.get("title", event.title)
        event.type = data.get("type", event.type)
        event.venue = data.get("venue", event.venue)
        event.start = parse_datetime(data.get("start")) or event.start
        event.end = parse_datetime(data["end"]) if data.get("end") else None
        event.is_public = data.get("is_public", event.is_public)
        event.save()
        EventLog.objects.create(event=event, action="edit", performed_by=request.user, details="Event edited.")
        return JsonResponse({"status":"ok"})
    except Event.DoesNotExist:
        return JsonResponse({"status":"error","message":"Event not found."}, status=404)

# Archive Event
@login_required
@role_required(['admin'])
@require_http_methods(["POST"])
def archive_event(request, event_id):
    try:
        event = Event.objects.get(pk=event_id, is_archived=False)
        event.is_archived = True
        event.save()
        EventLog.objects.create(event=event, action="archive", performed_by=request.user, details="Event archived.")
        return JsonResponse({"status":"ok"})
    except Event.DoesNotExist:
        return JsonResponse({"status":"error","message":"Event not found or already archived."}, status=404)


def generate_password():
    return secrets.token_urlsafe(10)

# ========== Add Partner ==========
# @login_required
# @role_required(['admin'])
# def add_partner(request):
#     if request.method == 'POST':
#         form = AddPartnerForm(request.POST)
#         if form.is_valid():
#             email = form.cleaned_data['email']
#             password = generate_password()
#             token = secrets.token_hex(16)

#             user = User.objects.create_user(
#                 email=email,
#                 password=password,
#             )
#             user.role = User.Role.PARTNER
#             user.is_verified = False
#             user.verification_token = token
#             user.save()

#             Partner.objects.create(user_account=user, company_name='')

#             verification_url = request.build_absolute_uri(
#                 reverse('verify_email', args=[token])
#             )

#             send_mail(
#                 subject='Verify Your Email - iKnowLGRC',
#                 message=f'''
# Welcome to iKnowLGRC!

# Your temporary password is: {password}

# Click the link to verify your email and complete your profile:
# {verification_url}
#                 ''',
#                 from_email='noreply@iknowlgrc.com',
#                 recipient_list=[email],
#             )

#             messages.success(request, f'Partner invitation sent to {email}')
#             return redirect('partner_list')
#     else:
#         form = AddPartnerForm()

#     return render(request, 'partner/add_partner.html', {'form': form})


# # ========== Add Stakeholder ==========
# @login_required
# @role_required(['admin'])
# def add_stakeholder(request):
#     if request.method == 'POST':
#         form = AddStakeholderForm(request.POST)
#         if form.is_valid():
#             email = form.cleaned_data['email']
#             password = generate_password()
#             token = secrets.token_hex(16)

#             user = User.objects.create_user(
#                 email=email,
#                 password=password,
#             )
#             user.role = User.Role.STAKEHOLDER
#             user.is_verified = False
#             user.verification_token = token
#             user.save()

#             Stakeholder.objects.create(user_account=user, organization_name='')

#             verification_url = request.build_absolute_uri(
#                 reverse('verify_email', args=[token])
#             )

#             send_mail(
#                 subject='Verify Your Email - iKnowLGRC',
#                 message=f'''
# Welcome to iKnowLGRC!

# Your temporary password is: {password}

# Click the link to verify your email and complete your profile:
# {verification_url}
#                 ''',
#                 from_email='noreply@iknowlgrc.com',
#                 recipient_list=[email],
#             )

#             messages.success(request, f'Stakeholder invitation sent to {email}')
#             return redirect('stakeholder_list')
#     else:
#         form = AddStakeholderForm()

#     return render(request, 'stakeholder/add_stakeholder.html', {'form': form})


# ========== Add Staff ==========

@login_required
@role_required(['admin'])
def add_staff(request, token):
    admin_data = get_admin_data_or_redirect(request)

    if request.method == 'POST':
        form = AddStaffForm(request.POST, request.FILES)
        if form.is_valid():
            email = form.cleaned_data['email']
            password = secrets.token_urlsafe(10)
            token_value = secrets.token_hex(16)

            if User.objects.filter(email=email).exists():
                messages.error(request, f"User with email {email} already exists.")
                return render(request, 'staff/add_staff.html', {'form': form, 'token': token})

            user = User.objects.create_user(email=email, password=password)
            user.role = User.Role.STAFF
            user.is_verified = False
            user.verification_token = token_value
            user.save()

            # Create token URL
            TokenURL.objects.create(user=user, token=token_value)

            # Create staff profile
            staff = form.save(commit=False)
            staff.user_account = user

            # Save uploaded profile and ID pictures as BLOB
            profile_pic = request.FILES.get('profile_picture')
            id_pic = request.FILES.get('id_picture')

            if profile_pic:
                staff.profile_picture = profile_pic.read()
            if id_pic:
                staff.id_picture = id_pic.read()

            staff.save()

            verification_url = request.build_absolute_uri(reverse('verify_email', args=[token_value]))

            send_mail(
                subject='Verify Your Email - iKnowLGRC',
                message=(
                    f"Welcome to iKnowLGRC!\n\n"
                    f"Your temporary password is: {password}\n\n"
                    f"Please verify your email and complete your profile by visiting this link:\n{verification_url}\n\n"
                    f"If you did not request this, you can ignore this email."
                ),
                from_email='noreply@iknowlgrc.com',
                recipient_list=[email],
            )

            messages.success(request, f"Invitation sent to {email}")
            return redirect('admin_home', token=token)

        print("Form errors:", form.errors)
    else:
        form = AddStaffForm()

    context = {
        "title": "Add Staff",
        "form": form,
        "admin_data": admin_data,
        "active_page" : "add_staff",
        "token": token,
    }
    return render(request, 'staff/add_staff.html', context)



def verify_email(request, token):
    user = get_object_or_404(User, verification_token=token)

    if user.is_verified:
        return HttpResponse("Email is already verified. You can log in.")

    user.is_verified = True
    user.verification_token = None  # Invalidate token
    user.save()

    return HttpResponse("Email verified! You may now log in and complete your profile.")

# Working as Fucked
# @login_required
# @role_required(['admin'])
# def upload_document(request, token):
#     full_text = ""
#     extracted_summary = ""
#     tables = []

#     if request.method == 'POST':
#         form = DocumentForm(request.POST, request.FILES)
#         if form.is_valid():
#             doc = form.save(commit=False)
#             file = request.FILES['file']
#             ext = file.name.lower().split('.')[-1]

#             if ext == 'pdf':
#                 full_text, tables = extract_text_and_tables_from_pdf(file)
#             elif ext == 'docx':
#                 full_text, tables = extract_text_and_tables_from_docx(file)

#             extracted_summary = extract_important_info(full_text)

#             doc.extracted_summary = extracted_summary
#             doc.full_text = full_text
#             # Optionally save tables as JSON string if you want to store them:
#             # import json
#             # doc.extracted_tables = json.dumps(tables)
#             doc.save()

#             return render(request, 'functions/file_uploads.html', {
#                 'form': DocumentForm(),
#                 'uploaded_text': full_text,
#                 'extracted_summary': extracted_summary,
#                 'tables': tables,
#                 'token': token,
#                 'title': 'Upload Document',
#                 'active_page': 'upload_document',
#                 'message': 'Upload successful!',
#             })
#     else:
#         form = DocumentForm()

#     return render(request, 'functions/file_uploads.html', {
#         'form': form,
#         'token': token,
#         'title': 'Upload Document',
#         'active_page': 'upload_document',
#     })

# This is Accurate
@login_required
@role_required(['admin'])
def upload_document(request, token):

    admin_data = get_admin_data_or_redirect(request)

    full_text = ""
    extracted_summary = ""
    tables = []

    if request.method == 'POST':
        form = DocumentForm(request.POST, request.FILES)
        if form.is_valid():
            doc = form.save(commit=False)
            file = request.FILES['file']
            ext = file.name.lower().split('.')[-1]

            if ext == 'pdf':
                full_text, tables = extract_text_and_tables_from_pdf(file)
                if not full_text.strip():  # fallback if no text
                    full_text, tables = extract_text_from_pdf(file)
            elif ext == 'docx':
                full_text, tables = extract_text_and_tables_from_docx(file)

            info = extract_important_info(full_text)
            print("🧪 INFO RETURNED:", info, type(info))

            extracted_summary = info.get("summary", "")
            doc.extracted_summary = extracted_summary


            doc.keywords = request.POST.get("keywords", info.get("keywords", ""))
            doc.authors = request.POST.get("authors", info.get("authors", ""))
            doc.department = request.POST.get("department", info.get("department", ""))

            date_str = request.POST.get("date_issued") or info.get("date_issued", "")
            if date_str:
                try:
                    doc.date_issued = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
                except ValueError:
                    print("⚠️ Invalid date format for 'date_issued':", date_str)
                    doc.date_issued = None
            else:
                doc.date_issued = timezone.now().date()
                            
            doc.full_text = full_text
            doc.public_impact = get_public_impact_analysis_groq(full_text)
            doc.extracted_tables = tables if tables else None

            doc.is_archived = False  

            doc.save()

            # ✅ Log this action
            DocumentLog.objects.create(
                document=doc,
                user=request.user,
                action="upload",
                details="Document uploaded successfully"
            )

            messages.success(request, "Upload successful!")

            return render(request, 'functions/file_uploads.html', {
                'form': DocumentForm(),
                'uploaded_text': full_text,
                'extracted_summary': extracted_summary,
                'tables': tables,
                'public_impact': doc.public_impact,  # ✅ Add this line
                'token': token,
                'title': 'Upload Document',
                'active_page': 'upload_document',
                'message': 'Upload successful!',
                "admin_data": admin_data,
            })
    else:
        form = DocumentForm()

    context = {
            'form': form,
            'token': token,
            'title': 'Upload Document',
            'active_page': 'upload_document',
            "admin_data": admin_data,
    }
    return render(request, 'functions/file_uploads.html', context)

# @login_required
# @role_required(['admin'])
# def upload_document(request):
#     if request.method == 'POST':
#         form = DocumentForm(request.POST, request.FILES)
#         if form.is_valid():
#             doc = form.save(commit=False)
#             file = request.FILES.get('file')

#             if not file:
#                 form.add_error('file', 'No file uploaded.')
#             else:
#                 ext = file.name.lower().split('.')[-1]

#                 if ext == 'pdf':
#                     full_text = extract_text_from_pdf(file)
#                 elif ext == 'docx':
#                     full_text = extract_text_from_docx(file)
#                 else:
#                     full_text = ''

#                 important_info = extract_important_info(full_text)
#                 doc.extracted_summary = important_info
#                 doc.save()
#                 return redirect('document_list')  # Change to your desired redirect url

#         # If form invalid or file missing, it will fall through to render form with errors

#     else:
#         form = DocumentForm()

#     context = {
#         'form': form,
#         'active_page': 'upload_document',
#         'title': 'Upload Document',
#     }

#     return render(request, 'functions/file_uploads.html', context)

# For Fulltext
# @login_required
# @role_required(['admin'])
# def upload_document(request, token):
#     full_text = ""
#     extracted_summary = ""
    
#     if request.method == 'POST':
#         form = DocumentForm(request.POST, request.FILES)
#         if form.is_valid():
#             doc = form.save(commit=False)
#             file = request.FILES['file']
#             ext = file.name.lower().split('.')[-1]

#             if ext == 'pdf':
#                 full_text = extract_text_from_pdf(file)
#             elif ext == 'docx':
#                 full_text = extract_text_from_docx(file)

#             extracted_summary = extract_important_info(full_text)
#             doc.extracted_summary = extracted_summary
#             doc.save()

#             return render(request, 'functions/file_uploads.html', {
#                 'form': DocumentForm(),  # reset form
#                 'uploaded_text': full_text,
#                 'extracted_summary': extracted_summary,
#                 'token': token,
#                 'title': 'Upload Document',
#                 'active_page': 'upload_document',
#                 'message': 'Upload successful!',
#             })
#     else:
#         form = DocumentForm()

#     return render(request, 'functions/file_uploads.html', {
#         'form': form,
#         'token': token,
#         'title': 'Upload Document',
#         'active_page': 'upload_document',
#     })


@login_required
@role_required(['admin'])
def document_list(request, token):
    admin_data = get_admin_data_or_redirect(request)
    documents = Document.objects.all()

    for doc in documents:
        name, ext = os.path.splitext(doc.file.name or "")
        doc.file_ext = ext.lower().lstrip('.') if ext else ''


    documents_json = json.dumps([
        {
            'id': doc.id,
            'title': doc.title,
            'category': doc.category.title(),
            'uploaded_at': doc.uploaded_at.strftime('%B %d, %Y'),
            'date_issued': doc.date_issued.strftime('%B %d, %Y') if doc.date_issued else None,
            'file_ext': doc.file_ext,
            'authors': doc.authors,
            'description': doc.description,
            'extracted_summary': doc.extracted_summary,
            'public_impact': doc.public_impact,
            'department': doc.department,
            'keywords' : doc.keywords
        } for doc in documents
    ], cls=DjangoJSONEncoder)

    context = {
        'documents': documents,
        'documents_json': documents_json,
        'title': 'Document List',
        'active_page': 'document_list',
        'token': token,
        "admin_data": admin_data,
    }
    return render(request, 'functions/document_list.html', context)
