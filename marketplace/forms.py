from django import forms

from .models import Produce


class ProduceForm(forms.ModelForm):
    harvest_date = forms.DateField(
        required=False, widget=forms.DateInput(attrs={"type": "date"})
    )

    class Meta:
        model = Produce
        fields = [
            "name", "category", "description", "price", "unit",
            "quantity", "image", "harvest_date", "growing_method",
        ]