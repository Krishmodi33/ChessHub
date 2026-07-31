from django.conf import settings
from django.db import models


class PaymentOrder(models.Model):

    # Booking details are captured here at order-creation time (not read
    # from the client again at verification time) so that both the
    # browser-side verify callback AND the server-side webhook can
    # finalize the same booking from a single source of truth, keyed
    # only by razorpay_order_id (all a webhook payload ever gives us).

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="payment_orders"
    )

    razorpay_order_id = models.CharField(max_length=64, unique=True)
    razorpay_payment_id = models.CharField(max_length=64, blank=True, default="")

    booking_data = models.JSONField()

    amount = models.DecimalField(max_digits=8, decimal_places=2)

    fulfilled = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.razorpay_order_id} ({'fulfilled' if self.fulfilled else 'pending'})"
