"""Booking forms."""

from datetime import date, datetime

from django import forms
from django.core.exceptions import ValidationError
from django.db.models import Count

from .models import Booking

# Soft capacity: pending + approved bookings per date/slot before we mark it full.
MAX_BOOKINGS_PER_SLOT = 4


class BookingForm(forms.ModelForm):
    booking_time = forms.ChoiceField(
        choices=[],
        label="Preferred time slot",
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    class Meta:
        model = Booking
        fields = (
            "customer_name",
            "email",
            "phone",
            "guests",
            "booking_date",
            "booking_time",
            "table_type",
            "occasion",
            "special_request",
        )
        widgets = {
            "customer_name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. Rahul Sharma",
                    "autocomplete": "name",
                }
            ),
            "email": forms.EmailInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. rahul@email.com",
                    "autocomplete": "email",
                }
            ),
            "phone": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "e.g. +91 98765 43210",
                    "autocomplete": "tel",
                }
            ),
            "guests": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "max": 20,
                    "placeholder": "e.g. 2",
                }
            ),
            "booking_date": forms.DateInput(
                attrs={
                    "class": "form-control date-picker-input",
                    "type": "text",
                    "placeholder": "dd/mm/yyyy",
                    "autocomplete": "off",
                    "inputmode": "numeric",
                },
                format="%Y-%m-%d",
            ),
            "table_type": forms.Select(attrs={"class": "form-select"}),
            "occasion": forms.Select(attrs={"class": "form-select"}),
            "special_request": forms.Textarea(
                attrs={
                    "class": "form-control",
                    "rows": 3,
                    "placeholder": "e.g. High chair, cake, quiet corner… (optional)",
                }
            ),
        }
        labels = {
            "customer_name": "Name",
            "guests": "No. of persons",
            "booking_date": "Booking date",
            "table_type": "Table type",
            "occasion": "Occasion",
            "special_request": "Special request",
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.slot_availability = []
        today = date.today().isoformat()
        self.fields["booking_date"].widget.attrs["min"] = today
        self.fields["booking_date"].widget.attrs["data-min-date"] = today
        self.fields["booking_date"].input_formats = [
            "%Y-%m-%d",
            "%d/%m/%Y",
            "%d-%m-%Y",
            "%d.%m.%Y",
        ]

        # Use placeholders only — do not pre-fill name/email/phone/guests.
        if not self.is_bound:
            self.fields["customer_name"].initial = ""
            self.fields["email"].initial = ""
            self.fields["phone"].initial = ""
            self.fields["guests"].initial = None
            self.initial["customer_name"] = ""
            self.initial["email"] = ""
            self.initial["phone"] = ""
            self.initial["guests"] = None

        selected_date = self._resolve_selected_date()
        self._apply_slot_choices(selected_date)

    def _resolve_selected_date(self):
        raw = None
        if self.data:
            raw = self.data.get("booking_date")
        elif self.initial.get("booking_date"):
            raw = self.initial["booking_date"]
        if not raw:
            return date.today()
        if isinstance(raw, date):
            return raw
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
            try:
                return datetime.strptime(str(raw), fmt).date()
            except ValueError:
                continue
        return date.today()

    def _apply_slot_choices(self, selected_date: date):
        counts = {
            row["booking_time"]: row["c"]
            for row in Booking.objects.filter(
                booking_date=selected_date,
                status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
            )
            .values("booking_time")
            .annotate(c=Count("id"))
        }
        choices = [("", "Select a time slot")]
        availability = []
        for slot, label in Booking.TIME_SLOTS:
            taken = counts.get(slot, 0)
            remaining = max(0, MAX_BOOKINGS_PER_SLOT - taken)
            is_full = remaining == 0
            display = f"{label} — full" if is_full else f"{label} · {remaining} left"
            value = slot.strftime("%H:%M:%S")
            if is_full:
                # Keep option visible but unselectable via validation; mark in label.
                choices.append((value, display))
            else:
                choices.append((value, display))
            availability.append(
                {
                    "value": value,
                    "label": label,
                    "taken": taken,
                    "remaining": remaining,
                    "is_full": is_full,
                }
            )
        self.fields["booking_time"].choices = choices
        self.slot_availability = availability

    def clean_booking_date(self):
        booking_date = self.cleaned_data["booking_date"]
        if booking_date < date.today():
            raise ValidationError("Please choose today or a future date.")
        return booking_date

    def clean_guests(self):
        guests = self.cleaned_data["guests"]
        if guests < 1:
            raise ValidationError("At least 1 guest is required.")
        if guests > 20:
            raise ValidationError("For parties larger than 20, please call the restaurant.")
        return guests

    def clean(self):
        cleaned = super().clean()
        booking_date = cleaned.get("booking_date")
        booking_time_raw = cleaned.get("booking_time")
        if booking_date and booking_time_raw:
            try:
                booking_time = datetime.strptime(booking_time_raw, "%H:%M:%S").time()
            except (TypeError, ValueError):
                raise ValidationError("Please select a valid time slot.")
            cleaned["booking_time"] = booking_time
            if booking_date == date.today() and booking_time <= datetime.now().time():
                raise ValidationError("Please choose a later time slot for today.")
            taken = Booking.objects.filter(
                booking_date=booking_date,
                booking_time=booking_time,
                status__in=[Booking.Status.PENDING, Booking.Status.APPROVED],
            ).count()
            if taken >= MAX_BOOKINGS_PER_SLOT:
                raise ValidationError(
                    "That time slot is full. Please choose another slot."
                )
        return cleaned
