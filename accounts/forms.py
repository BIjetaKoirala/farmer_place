from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password

from .models import Message, Profile


class RegisterForm(forms.ModelForm):
    email = forms.EmailField(
        required=True, help_text="Used to reset your password with a one-time code."
    )
    password = forms.CharField(widget=forms.PasswordInput)
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    phone = forms.CharField(required=False)
    farm_name = forms.CharField(required=False)
    farm_location = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists.")
        return email

    def clean_password(self):
        password = self.cleaned_data["password"]
        validate_password(password)
        return password

    def clean(self):
        data = super().clean()
        if data.get("role") == "farmer" and not data.get("farm_name"):
            self.add_error("farm_name", "Farmers must enter a farm name.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.save()
        is_farmer = self.cleaned_data["role"] == "farmer"
        Profile.objects.create(
            user=user,
            role=self.cleaned_data["role"],
            phone=self.cleaned_data["phone"],
            farm_name=self.cleaned_data["farm_name"] if is_farmer else "",
            farm_location=self.cleaned_data["farm_location"] if is_farmer else "",
        )
        return user


class ProfileForm(forms.ModelForm):
    FARM_FIELDS = [
        "farm_name", "farm_location", "farming_practices",
        "farm_logo", "farm_photo", "verification_document",
    ]

    class Meta:
        model = Profile
        fields = ["phone"] + [
            "farm_name", "farm_location", "farming_practices",
            "farm_logo", "farm_photo", "verification_document",
        ]
        widgets = {"farming_practices": forms.Textarea(attrs={"rows": 4})}
        help_texts = {
            "verification_document": "Upload a land certificate, farmer ID or similar proof. Only the admin can review it.",
            "farming_practices": "Tell buyers how you grow your produce (for example organic, no synthetic pesticides).",
            "farm_logo": "A square PNG or JPG works best. It appears on your farm card and farm page.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.role != "farmer":
            for name in self.FARM_FIELDS:
                self.fields.pop(name)

    def clean(self):
        data = super().clean()
        if self.instance.role == "farmer" and not data.get("farm_name"):
            self.add_error("farm_name", "Farmers must enter a farm name.")
        return data

class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3, "placeholder": "Write a message..."})
        }
        labels = {"body": ""}


class ForgotPasswordForm(forms.Form):
    email = forms.EmailField(label="Email address")


class ResetPasswordForm(forms.Form):
    code = forms.CharField(
        label="6-digit code",
        min_length=6,
        max_length=6,
        widget=forms.TextInput(
            attrs={"inputmode": "numeric", "autocomplete": "one-time-code"}
        ),
    )
    new_password1 = forms.CharField(label="New password", widget=forms.PasswordInput)
    new_password2 = forms.CharField(label="Confirm new password", widget=forms.PasswordInput)

    def clean_code(self):
        return self.cleaned_data["code"].strip()

    def clean(self):
        data = super().clean()
        p1, p2 = data.get("new_password1"), data.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "The two passwords do not match.")
        return data