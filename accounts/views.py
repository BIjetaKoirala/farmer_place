import secrets
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import (
    ForgotPasswordForm,
    MessageForm,
    ProfileForm,
    RegisterForm,
    ResetPasswordForm,
)
from .models import Message, Notification, PasswordResetOTP


def register(request):
    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("home")
    return render(request, "accounts/register.html", {"form": form})


def _role(user):
    profile = getattr(user, "profile", None)
    return profile.role if profile else None


def _send_otp(user, code):
    send_mail(
        "Your Farmer's Marketplace password reset code",
        (
            f"Hello {user.username},\n\n"
            f"Your password reset code is {code}\n\n"
            f"It expires in {PasswordResetOTP.LIFETIME_MINUTES} minutes. "
            "If you did not ask for this, you can ignore this email.\n"
        ),
        None,
        [user.email],
        fail_silently=False,
    )


def forgot_password(request):
    form = ForgotPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if user:
            recent = PasswordResetOTP.objects.filter(
                user=user, created_at__gte=timezone.now() - timedelta(seconds=60)
            ).exists()
            if not recent:
                PasswordResetOTP.objects.filter(user=user, used=False).update(used=True)
                code = f"{secrets.randbelow(1_000_000):06d}"
                PasswordResetOTP.objects.create(user=user, code_hash=make_password(code))
                try:
                    _send_otp(user, code)
                except Exception as exc:
                    print("EMAIL ERROR:", repr(exc))
                    messages.error(
                        request, "We could not send the email right now. Please try again later."
                    )
                    return render(request, "accounts/forgot_password.html", {"form": form})
        request.session["reset_email"] = email
        messages.info(
            request,
            "If that email is registered, a 6-digit code has been sent. It expires in 10 minutes.",
        )
        return redirect("reset_password")
    return render(request, "accounts/forgot_password.html", {"form": form})


def reset_password(request):
    email = request.session.get("reset_email")
    if not email:
        return redirect("forgot_password")

    form = ResetPasswordForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = User.objects.filter(email__iexact=email, is_active=True).first()
        otp = None
        if user:
            otp = (
                PasswordResetOTP.objects.filter(user=user, used=False)
                .order_by("-created_at")
                .first()
            )

        if otp is None or not otp.is_valid():
            form.add_error(None, "That code is invalid or has expired. Please request a new one.")
        elif not otp.matches(form.cleaned_data["code"]):
            otp.attempts += 1
            otp.save()
            form.add_error("code", "Incorrect code.")
        else:
            password = form.cleaned_data["new_password1"]
            try:
                validate_password(password, user)
            except ValidationError as error:
                for message in error.messages:
                    form.add_error("new_password1", message)
            else:
                user.set_password(password)
                user.save()
                otp.used = True
                otp.save()
                request.session.pop("reset_email", None)
                messages.success(request, "Your password has been changed. Please log in.")
                return redirect("login")

    return render(request, "accounts/reset_password.html", {"form": form, "email": email})


@login_required
def profile_edit(request):
    profile = getattr(request.user, "profile", None)
    if profile is None:
        messages.error(request, "This account has no profile. Use the admin site instead.")
        return redirect("home")
    form = ProfileForm(request.POST or None, request.FILES or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("profile_edit")
    return render(request, "accounts/profile_form.html", {"form": form, "profile": profile})


@login_required
def notification_list(request):
    items = Notification.objects.filter(user=request.user)[:50]
    return render(request, "accounts/notifications.html", {"items": items})


@login_required
def notification_open(request, pk):
    note = get_object_or_404(Notification, pk=pk, user=request.user)
    note.is_read = True
    note.save()
    if note.link.startswith("/"):
        return redirect(note.link)
    return redirect("notification_list")


@login_required
@require_POST
def notification_mark_all(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect("notification_list")


@login_required
def inbox(request):
    all_msgs = Message.objects.filter(
        Q(sender=request.user) | Q(recipient=request.user)
    ).select_related("sender", "recipient")
    conversations = {}
    for m in all_msgs:
        partner = m.recipient if m.sender_id == request.user.id else m.sender
        convo = conversations.setdefault(
            partner.pk, {"partner": partner, "last": m, "unread": 0}
        )
        if m.recipient_id == request.user.id and not m.is_read:
            convo["unread"] += 1
    return render(request, "accounts/inbox.html", {"conversations": conversations.values()})


@login_required
def thread(request, user_id):
    other = get_object_or_404(User, pk=user_id)
    if other == request.user or {_role(request.user), _role(other)} != {"farmer", "buyer"}:
        messages.error(request, "Messages can only be sent between a buyer and a farmer.")
        return redirect("home")

    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        msg = form.save(commit=False)
        msg.sender = request.user
        msg.recipient = other
        msg.save()
        return redirect("thread", user_id=other.pk)

    Message.objects.filter(sender=other, recipient=request.user, is_read=False).update(
        is_read=True
    )
    thread_messages = Message.objects.filter(
        Q(sender=request.user, recipient=other) | Q(sender=other, recipient=request.user)
    ).order_by("created_at")
    return render(
        request,
        "accounts/thread.html",
        {"other": other, "thread_messages": thread_messages, "form": form},
    )