import json
import datetime

import jwt
from django.conf import settings
from django.http import JsonResponse, HttpResponseNotAllowed
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from .models import *
from .forms import RegisterForm
from .jwt_auth import jwt_required

@ensure_csrf_cookie
@csrf_protect
def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST, request.FILES)

        if form.is_valid():

            email = form.cleaned_data['email']
            user = User.objects.create_user(
                username=email,
                email=email,
                password=form.cleaned_data['password']
            )

            profile = form.save(commit=False)
            profile.user = user
            profile.save()

            return redirect("login")

    else:
        form = RegisterForm()

    return render(request, "users/register.html", {"form": form})

@ensure_csrf_cookie
@csrf_protect
def login_view(request):

    if request.method == "POST":

        email = request.POST.get("email")
        password = request.POST.get("password")

        user = authenticate(
            request,
            username=email,
            password=password
        )

        if user is None and email:
            try:
                existing_user = User.objects.get(email=email)
                user = authenticate(
                    request,
                    username=existing_user.username,
                    password=password
                )
            except User.DoesNotExist:
                user = None

        if user is not None:
            login(request, user)
            return redirect("dashboard")

        return render(
            request,
            "users/login.html",
            {
                "error": "Invalid username/email or password"
            }
        )

    return render(request, "users/login.html")

def create_jwt_token(user):
    now = datetime.datetime.utcnow()
    payload = {
        'user_id': user.id,
        'email': user.email,
        'iat': now,
        'exp': now + datetime.timedelta(seconds=settings.JWT_EXPIRATION_DELTA),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


@csrf_protect
def obtain_jwt_token(request):
    if request.method != 'POST':
        return HttpResponseNotAllowed(['POST'])

    data = {}
    if request.content_type == 'application/json':
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({'detail': 'Invalid JSON.'}, status=400)
    else:
        data = request.POST

    email = data.get('email')
    password = data.get('password')

    if not email or not password:
        return JsonResponse({'detail': 'Email and password are required.'}, status=400)

    user = authenticate(request, username=email, password=password)
    if user is None:
        try:
            existing_user = User.objects.get(email=email)
            user = authenticate(request, username=existing_user.username, password=password)
        except User.DoesNotExist:
            user = None

    if user is None:
        return JsonResponse({'detail': 'Invalid credentials.'}, status=401)

    token = create_jwt_token(user)
    return JsonResponse({
        'token': token,
        'user': {
            'id': user.id,
            'email': user.email,
            'full_name': getattr(user, 'profile', None) and user.profile.full_name or '',
        }
    })


def logout_view(request):
    logout(request)
    return redirect("login")


@jwt_required
def jwt_me(request):
    profile = getattr(request.user, "profile", None)

    return JsonResponse({
        "id": request.user.id,
        "email": request.user.email,
        "full_name": profile.full_name if profile else "",
    })