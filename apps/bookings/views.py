"""Booking views."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.urls import reverse
from django.views.generic import DetailView, FormView, ListView

from .forms import BookingForm
from .models import Booking
from .services import BookingService


class BookTableView(FormView):
    template_name = "bookings/book_table.html"
    form_class = BookingForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        return kwargs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = context.get("form")
        context["slot_availability"] = getattr(form, "slot_availability", [])
        return context

    def form_valid(self, form):
        user = self.request.user if self.request.user.is_authenticated else None
        booking = BookingService.create_booking(
            cleaned_data=form.cleaned_data,
            user=user,
        )
        messages.success(
            self.request,
            "Table booking submitted! We will confirm your reservation shortly.",
        )
        return redirect(
            "bookings:success",
            booking_number=booking.booking_number,
        )


class BookingSuccessView(DetailView):
    model = Booking
    template_name = "bookings/booking_success.html"
    context_object_name = "booking"
    slug_field = "booking_number"
    slug_url_kwarg = "booking_number"


class BookingDetailView(DetailView):
    model = Booking
    template_name = "bookings/booking_detail.html"
    context_object_name = "booking"
    slug_field = "booking_number"
    slug_url_kwarg = "booking_number"

    def get_queryset(self):
        qs = Booking.objects.all()
        if self.request.user.is_authenticated and not self.request.user.is_staff:
            qs = qs.filter(user=self.request.user)
        return qs


class MyBookingsView(LoginRequiredMixin, ListView):
    model = Booking
    template_name = "bookings/my_bookings.html"
    context_object_name = "bookings"
    paginate_by = 10

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user)
