"""Class-based views for authentication and profile management."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import LoginView, LogoutView, PasswordChangeView
from django.shortcuts import redirect
from django.urls import reverse_lazy
from django.views.generic import CreateView, DeleteView, FormView, TemplateView, UpdateView

from .forms import AddressForm, LoginForm, ProfileUpdateForm, RegisterForm
from .models import Address, LoyaltyAccount
from .services import UserRegistrationService


class RegisterView(FormView):
    form_class = RegisterForm
    template_name = "accounts/register.html"
    success_url = reverse_lazy("home:index")

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated:
            return redirect("home:index")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        user = UserRegistrationService.register(
            email=form.cleaned_data["email"],
            password=form.cleaned_data["password1"],
            first_name=form.cleaned_data.get("first_name", ""),
            last_name=form.cleaned_data.get("last_name", ""),
            phone=form.cleaned_data.get("phone", ""),
        )
        login(self.request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(
            self.request,
            "Welcome! Your account has been created successfully.",
        )
        return super().form_valid(form)


class UserLoginView(LoginView):
    form_class = LoginForm
    template_name = "accounts/login.html"
    redirect_authenticated_user = True

    def form_valid(self, form):
        remember = form.cleaned_data.get("remember_me")
        if not remember:
            self.request.session.set_expiry(0)
        else:
            self.request.session.set_expiry(60 * 60 * 24 * 30)
        messages.success(self.request, "You are now signed in.")
        return super().form_valid(form)


class UserLogoutView(LogoutView):
    next_page = reverse_lazy("home:index")

    def dispatch(self, request, *args, **kwargs):
        messages.info(request, "You have been signed out.")
        return super().dispatch(request, *args, **kwargs)


class ProfileView(LoginRequiredMixin, TemplateView):
    template_name = "accounts/profile.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["profile_form"] = ProfileUpdateForm(instance=self.request.user)
        context["addresses"] = self.request.user.addresses.all()
        try:
            context["loyalty_points"] = self.request.user.loyalty_account.points
        except LoyaltyAccount.DoesNotExist:
            context["loyalty_points"] = 0
        user = self.request.user
        if not user.referral_code:
            import secrets

            user.referral_code = secrets.token_hex(4).upper()
            user.save(update_fields=["referral_code"])
        context["referral_code"] = user.referral_code
        from apps.accounts.models import WalletAccount, MealSubscription

        wallet, _ = WalletAccount.objects.get_or_create(user=user)
        context["wallet_balance"] = wallet.balance
        context["meal_subscriptions"] = MealSubscription.objects.filter(
            user=user, is_active=True
        )
        return context


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    form_class = ProfileUpdateForm
    template_name = "accounts/profile_edit.html"
    success_url = reverse_lazy("accounts:profile")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        self.object = form.save()
        messages.success(self.request, "Profile updated successfully.")
        return redirect(self.get_success_url())


class UserPasswordChangeView(LoginRequiredMixin, PasswordChangeView):
    template_name = "accounts/password_change.html"
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        messages.success(self.request, "Your password has been updated.")
        return super().form_valid(form)


class AddressCreateView(LoginRequiredMixin, CreateView):
    template_name = "accounts/address_form.html"
    form_class = AddressForm
    success_url = reverse_lazy("accounts:profile")

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, "Address saved successfully.")
        return super().form_valid(form)


class AddressUpdateView(LoginRequiredMixin, UpdateView):
    template_name = "accounts/address_form.html"
    model = Address
    form_class = AddressForm
    success_url = reverse_lazy("accounts:profile")

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, "Address updated successfully.")
        return super().form_valid(form)


class AddressDeleteView(LoginRequiredMixin, DeleteView):
    template_name = "accounts/address_confirm_delete.html"
    model = Address
    success_url = reverse_lazy("accounts:profile")

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)
