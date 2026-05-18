from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth.hashers import check_password, make_password
from django.db import connection, IntegrityError
from django.utils import timezone
from django.utils.html import strip_tags
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from django.utils.encoding import force_bytes, force_str
from django.core.mail import send_mail, EmailMessage
from django.urls import reverse
from datetime import timedelta
from auth_app.models import User, FailedLoginAttempt, TokenURL
import uuid, requests, openai
from django.conf import settings
from django.template.loader import render_to_string
from django.contrib.auth import logout as auth_logout
from auth_app.models import User
from django.http import JsonResponse
import os

# Retrieve keys from environment variables
GOOGLE_API_KEY = os.getenv('GOOGLE_API_KEY')
SEARCH_ENGINE_ID = os.getenv('SEARCH_ENGINE_ID')
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
# Gemini URL – keep it here if it never changes
GEMINI_API_URL = 'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent'
openai.api_key = OPENAI_API_KEY

def login_page(request):
    if request.method == "POST":
        email = request.POST.get('email')
        password = request.POST.get('password')

        failed_attempt = FailedLoginAttempt.objects.filter(email=email).first()
        if failed_attempt and not failed_attempt.can_attempt_login():
            time_left = failed_attempt.lock_until - timezone.now()
            messages.warning(request, f"Too many failed attempts. Try again in {time_left.seconds} seconds.")
            return redirect('login')

        try:
            user = User.objects.get(email=email)

            if not user.is_verified:
                messages.error(request, "Please verify your email before logging in.")
                return redirect('login')

            if check_password(password, user.password):
                login(request, user)
                user.is_online = True
                user.save()

                token_url, created = TokenURL.objects.get_or_create(user=user)

                request.session['user_role'] = user.role
                request.session.save()

                if failed_attempt:
                    failed_attempt.failed_attempts = 0
                    failed_attempt.save()

                if user.role == 'admin':
                    return redirect('admin_home', token=token_url.token)
                elif user.role == 'staff':
                    return redirect('staff_home', token=token_url.token)
                elif user.role == 'nurse':
                    return redirect('nurse_dashboard', token=token_url.token)
                else:
                    messages.error(request, "Invalid role assigned.")
                    return redirect('login')
            else:
                if failed_attempt:
                    failed_attempt.failed_attempts += 1
                    if failed_attempt.failed_attempts >= 3:
                        failed_attempt.lock_until = timezone.now() + timedelta(minutes=3)
                    failed_attempt.save()
                else:
                    FailedLoginAttempt.objects.create(
                        email=email,
                        failed_attempts=1,
                        lock_until=timezone.now() + timedelta(minutes=3) if 1 >= 3 else None
                    )
                messages.error(request, "Invalid email or password.")
                return redirect('login')

        except User.DoesNotExist:
            messages.error(request, "Invalid email or password.")
            return redirect('login')

    return render(request, 'page-login.html', {"title": "Login Page"})

def logout(request):
    user = request.user

    user.is_online = False
    user.save()

    auth_logout(request)
    request.session.flush() 
    return redirect('login')

def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email")

        try:
            user = User.objects.get(email=email)
            token = str(uuid.uuid4())[:30]
            token_url, created = TokenURL.objects.get_or_create(user=user)
            token_url.token = token
            token_url.save()

            reset_link = f"{settings.BASE_URL}/reset-password/{token_url.token}/"

            send_mail(
                "Password Reset Request",
                f"Click the link to reset your password: {reset_link}",
                "noreply@yourapp.com",
                [email],
                fail_silently=False,
            )

            messages.success(request, "Check your email for a password reset link.")
        except User.DoesNotExist:
            messages.error(request, "User does not exist.")

    return render(request, "page-forgot.html", {"title": "Forgot Passwrod"})

def reset_password(request, token):
    try:
        token_url = TokenURL.objects.get(token=token)
        user = token_url.user

        if request.method == "POST":
            new_password = request.POST.get("password")
            confirm_password = request.POST.get("confirm_password")

            if new_password != confirm_password:
                messages.error(request, "Passwords do not match!")
                return redirect("reset-password", token=token)

            user.password = make_password(new_password)
            user.save()

            token_url.delete()

            messages.success(request, "Password updated successfully. You can now log in.")
            return redirect("login")

    except TokenURL.DoesNotExist:
        messages.error(request, "Invalid or expired reset link.")
        return redirect("forgot-password")

    return render(request, "page-reset.html", {"token": token})

def verify_email(request, token):
    try:
        user = User.objects.get(verification_token=token)
        user.is_verified = True
        user.verification_token = None
        user.save()

        messages.success(request, "Email verified! You can now log in.")

        subject = "Welcome to iKnowLGRC System - Your Email is Verified ✅"
        html_message = render_to_string('emails/welcome_email.html', {'email': user.email})
        plain_message = strip_tags(html_message)

        email_message = EmailMessage(subject, html_message, settings.DEFAULT_FROM_EMAIL, [user.email])
        email_message.content_subtype = "html"
        email_message.send()

        if user.role == User.Role.PARTNER:
            return redirect('partner_profile_edit')
        elif user.role == User.Role.STAFF:
            return redirect('staff_profile_edit')
        elif user.role == User.Role.STAKEHOLDER:
            return redirect('stakeholder_profile_edit')
        else:
            return redirect('login')
    except User.DoesNotExist:
        messages.error(request, "Invalid or expired verification link.")
        return redirect('login')

def signup_page(request):
    if request.method == 'POST':
        email = request.POST['email']
        password = request.POST['password']
        confirm_password = request.POST['confirm_password']
        
        if password != confirm_password:
            messages.error(request, "Passwords do not match!")
            return redirect('signup')

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already in use.")
            return redirect('signup')

        hashed_password = make_password(password)
        verification_token = str(uuid.uuid4())

        try:
            user = User.objects.create(
                email=email,
                password=hashed_password,
                role=User.Role.USER,
                is_online=False,
                is_archived=False,
                is_verified=False,
                is_staff=False,
                verification_token=verification_token
            )

            verification_link = request.build_absolute_uri(
                reverse('verify_email', args=[verification_token])
            )

            subject = "iKnowLGRC System - Email Verification Required"
            html_message = render_to_string('emails/verification_email.html', {'verification_link': verification_link})
            plain_message = strip_tags(html_message)

            email_message = EmailMessage(subject, html_message, settings.DEFAULT_FROM_EMAIL, [email])
            email_message.content_subtype = "html"
            email_message.send()

            messages.success(request, "Signup successful! Please check your email to verify your account.")
            return redirect('login')

        except Exception as e:
            print(f"Signup Error: {e}")
            messages.error(request, "Something went wrong during signup.")
            return redirect('signup')

    return render(request, 'page-signup.html')


def landing(request):
    return render(request, 'home/index.html', {"title": "DILG-LGRC LAGUNA"})


def chatbot(request):
    return render(request, 'users/chatbot.html', {"title": "DILG-LGRC LAGUNA AI Chatbot"})

def classify_prompt(user_input):
    text = user_input.lower()
    
    meaning_keywords = ['what is', 'meaning of', 'define', 'definition of']
    document_keywords = [
        'republic act', 'ra ', 'r.a.', 'batas', 'law', 'act no', 'act number',
        'memo', 'memorandum', 'circular', 'ordinance', 'resolution', 'proclamation'
    ]

    if any(k in text for k in meaning_keywords):
        return {"type": "meaning", "topic": user_input}
    elif any(k in text for k in document_keywords):
        return {"type": "document", "topic": user_input}
    else:
        return {"type": "chat", "topic": user_input}


def chatbot_api(request):
    user_message = request.GET.get('q', '').strip()
    if not user_message:
        return JsonResponse({'error': 'No input provided'}, status=400)


    conversation = request.session.get('chat_history', [])

    conversation.append({
        "role": "user",
        "parts": [{"text": user_message}]
    })

    classification = classify_prompt(user_message)
    ctype = classification["type"]
    topic = classification["topic"]


    if ctype == "document":
        search_url = 'https://www.googleapis.com/customsearch/v1'
        params = {
            'key': GOOGLE_API_KEY,
            'cx': SEARCH_ENGINE_ID,
            'q': f"{topic} (site:dilg.gov.ph OR site:officialgazette.gov.ph OR site:legacy.senate.gov.ph) filetype:pdf"
        }
        response = requests.get(search_url, params=params)

        if response.status_code != 200:
            return JsonResponse({'type': 'error', 'response': 'Failed to search documents.'}, status=500)

        results = response.json().get('items', [])
        if not results:
            return JsonResponse({'type': 'text', 'response': f"No official documents found for '{topic}'."})

        top_result = results[0]
        title = top_result.get('title')
        link = top_result.get('link')
        snippet = top_result.get('snippet')

        # ✅ Generate short description using Gemini
        try:
            summary_prompt = {
                "contents": [{
                    "role": "user",
                    "parts": [{
                        "text": f"""Summarize this document in one short sentence:
    Title: {title}
    Snippet: {snippet}
    Give a brief explanation in plain English."""
                    }]
                }]
            }

            headers = {'Content-Type': 'application/json'}
            ai_response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                headers=headers,
                json=summary_prompt
            )

            if ai_response.status_code == 200:
                ai_data = ai_response.json()
                short_description = ai_data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', '')
            else:
                short_description = "This appears to be an official document relevant to your query."

        except Exception as e:
            print(f"Summary generation error: {str(e)}")  # DEBUG
            short_description = "This appears to be an official document relevant to your query."

        return JsonResponse({
            'type': 'file',
            'title': title,
            'link': link,
            'snippet': snippet,
            'description': short_description  # ✅ This is new
        })

    elif ctype == "meaning":
        print("Classified as MEANING query")  # DEBUG
        answer = f"The meaning or definition of **{topic}** is being processed..."
        # You can improve this by calling an LLM or dictionary API
        return JsonResponse({'type': 'text', 'response': answer})

    else:
        print("Classified as GENERAL chat")  # DEBUG
        # Limit conversation history (optional)
        MAX_HISTORY = 10
        conversation = conversation[-MAX_HISTORY:]

        headers = {'Content-Type': 'application/json'}
        gemini_payload = {"contents": conversation}

        try:
            ai_response = requests.post(
                f"{GEMINI_API_URL}?key={GEMINI_API_KEY}",
                headers=headers,
                json=gemini_payload
            )

            if ai_response.status_code != 200:
                return JsonResponse({'type': 'text', 'response': 'Sorry, the assistant could not respond right now.'})

            gemini_data = ai_response.json()
            answer = gemini_data.get('candidates', [{}])[0].get('content', {}).get('parts', [{}])[0].get('text', 'No answer returned.')

            # Save model reply
            conversation.append({
                "role": "model",
                "parts": [{"text": answer}]
            })
            request.session['chat_history'] = conversation

            return JsonResponse({'type': 'text', 'response': answer})

        except Exception as e:
            return JsonResponse({'error': 'Gemini error', 'message': str(e)}, status=500)