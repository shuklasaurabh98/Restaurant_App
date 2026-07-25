"""Menu forms."""

from django import forms


class ReviewForm(forms.Form):
    rating = forms.IntegerField(
        min_value=1,
        max_value=5,
        initial=5,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1, "max": 5}),
    )
    comment = forms.CharField(
        max_length=800,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "How was this dish?",
            }
        ),
    )
    photo = forms.ImageField(required=False)
