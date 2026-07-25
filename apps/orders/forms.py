"""Checkout and order forms."""

from django import forms

from apps.orders.models import Order


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(
        max_length=120,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}),
    )
    customer_phone = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone number"}),
    )
    customer_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(
            attrs={"class": "form-control", "placeholder": "Email (for guest orders)"}
        ),
    )
    fulfillment_type = forms.ChoiceField(
        choices=Order.FulfillmentType.choices,
        initial=Order.FulfillmentType.DELIVERY,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
    )
    delivery_address = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 3,
                "placeholder": "House no., street, landmark, city",
            }
        ),
    )
    special_instructions = forms.CharField(
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control",
                "rows": 2,
                "placeholder": "Less spicy, extra napkins, etc. (optional)",
            }
        ),
    )
    coupon_code = forms.CharField(
        required=False,
        max_length=40,
        widget=forms.TextInput(
            attrs={"class": "form-control", "placeholder": "Coupon code (optional)"}
        ),
    )
    tip_amount = forms.DecimalField(
        required=False,
        min_value=0,
        max_digits=10,
        decimal_places=2,
        initial=0,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control",
                "min": "0",
                "step": "1",
                "placeholder": "Tip ₹ (optional)",
            }
        ),
    )
    payment_method = forms.ChoiceField(
        choices=Order.PaymentMethod.choices,
        initial=Order.PaymentMethod.COD,
        widget=forms.RadioSelect(attrs={"class": "form-check-input"}),
    )
    redeem_points = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
        label="Redeem loyalty points",
    )
    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        required=False,
        widget=forms.NumberInput(attrs={"class": "form-control", "min": 1}),
    )

    def clean(self):
        cleaned = super().clean()
        fulfillment = cleaned.get("fulfillment_type")
        address = (cleaned.get("delivery_address") or "").strip()
        if fulfillment == Order.FulfillmentType.DELIVERY and not address:
            self.add_error("delivery_address", "Required for delivery orders.")
        code = (cleaned.get("coupon_code") or "").strip().upper()
        cleaned["coupon_code"] = code
        cleaned["tip_amount"] = cleaned.get("tip_amount") or 0
        return cleaned
