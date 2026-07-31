from django.contrib import admin

from .models import PaymentOrder


@admin.register(PaymentOrder)
class PaymentOrderAdmin(admin.ModelAdmin):
    list_display = (
        "razorpay_order_id",
        "razorpay_payment_id",
        "user",
        "amount",
        "fulfilled",
        "created_at",
    )
    list_filter = ("fulfilled",)
    search_fields = ("razorpay_order_id", "razorpay_payment_id", "user__email")
