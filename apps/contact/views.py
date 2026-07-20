"""Contact page views."""

from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import FormView, TemplateView

from .forms import ContactForm
from .services import ContactService


class ContactView(FormView):
    template_name = "contact/contact.html"
    form_class = ContactForm
    success_url = reverse_lazy("contact:success")

    def form_valid(self, form):
        ContactService.submit(form.cleaned_data)
        messages.success(
            self.request,
            "Thank you! Your message has been sent. We’ll reply soon.",
        )
        return super().form_valid(form)


class ContactSuccessView(TemplateView):
    template_name = "contact/contact_success.html"
