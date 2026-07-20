"""Contact enquiry models."""

from django.db import models


class ContactMessage(models.Model):
    class InquiryType(models.TextChoices):
        GENERAL = "general", "General enquiry"
        RESERVATION = "reservation", "Reservation help"
        CATERING = "catering", "Catering / events"
        FEEDBACK = "feedback", "Feedback"
        COMPLAINT = "complaint", "Complaint"
        CAREERS = "careers", "Careers"
        OTHER = "other", "Other"

    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    inquiry_type = models.CharField(
        max_length=20,
        choices=InquiryType.choices,
        default=InquiryType.GENERAL,
    )
    subject = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "contact message"
        verbose_name_plural = "contact messages"

    def __str__(self):
        return f"{self.subject} — {self.name}"
