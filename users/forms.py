from django import forms
from django.contrib.auth.models import User
from .models import Profile

class RegisterForm(forms.ModelForm):
    email = forms.EmailField()

    password = forms.CharField(
        widget=forms.PasswordInput()
    )

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('A user with this email already exists.')
        return email

    class Meta:
        model = Profile
        fields = [
            'full_name',
            'age',
            'gender',
            'profile_picture'
        ]