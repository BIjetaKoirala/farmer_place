from django import forms

from .models import Produce, Review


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


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "comment"]
        widgets = {"comment": forms.Textarea(attrs={"rows": 3})}