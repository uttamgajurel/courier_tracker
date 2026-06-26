from django import forms
from .models import Parcel

class ParcelForm(forms.ModelForm):
    class Meta:
        model  = Parcel
        fields = ['tracking_number', 'sender_name', 'recipient_name',
                  'recipient_address', 'recipient_email', 'recipient_phone',
                  'photo', 'weight', 'length', 'width', 'height', 'status']

        widgets = {
            'tracking_number':   forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. JP123456'}),
            'sender_name':       forms.TextInput(attrs={'class': 'form-control'}),
            'recipient_name':    forms.TextInput(attrs={'class': 'form-control'}),
            'recipient_address': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'recipient_email':   forms.EmailInput(attrs={'class': 'form-control'}),
            'recipient_phone':   forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+81XXXXXXXXXX'}),
            'photo':             forms.FileInput(attrs={'class': 'form-control'}),
            'weight':            forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'kg'}),
            'length':            forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'cm'}),
            'width':             forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'cm'}),
            'height':            forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'cm'}),
            'status':            forms.Select(attrs={'class': 'form-select'}),
        }