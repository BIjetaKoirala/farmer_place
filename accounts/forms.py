from django import forms
from django.contrib.auth.models import User

from .models import Profile


class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    role = forms.ChoiceField(choices=Profile.ROLE_CHOICES)
    phone = forms.CharField(required=False)
    farm_name = forms.CharField(required=False)
    farm_location = forms.CharField(required=False)

    class Meta:
        model = User
        fields = ["username", "email", "password"]

    def clean(self):
        data = super().clean()
        if data.get("role") == "farmer" and not data.get("farm_name"):
            self.add_error("farm_name", "Farmers must enter a farm name.")
        return data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        user.save()
        Profile.objects.create(
            user=user,
            role=self.cleaned_data["role"],
            phone=self.cleaned_data["phone"],
            farm_name=self.cleaned_data["farm_name"],
            farm_location=self.cleaned_data["farm_location"],
        )
        return user