import json
import logging

import razorpay

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from booking.services import BookingService

from .models import PaymentOrder

logger = logging.getLogger(__name__)

client = razorpay.Client(
    auth=(
        settings.RAZORPAY_KEY_ID,
        settings.RAZORPAY_KEY_SECRET
    )
)


@login_required(login_url="login")
@require_POST
def create_order(request):

    try:
        data = json.loads(request.body)

        booking = data.get("booking", {})

        # The amount charged must come from our own price calculation,
        # not from whatever the client sends - otherwise a modified
        # request could create a Razorpay order for less than the
        # booking actually costs.
        check = BookingService.check_booking(booking)

        if not check["success"]:
            return JsonResponse({
                "success": False,
                "message": check["message"]
            })

        amount = check["total"]

        order = client.order.create({
            "amount": int(amount * 100),
            "currency": "INR",
            "payment_capture": 1
        })

        # Booking details are stored now, keyed by order_id, so that
        # BOTH the browser-side verify call below AND the Razorpay
        # webhook (which only ever receives an order_id/payment_id,
        # never the original booking form data) can finalize this
        # exact booking from one shared source of truth.
        PaymentOrder.objects.create(
            user=request.user,
            razorpay_order_id=order["id"],
            booking_data=booking,
            amount=amount,
        )

        return JsonResponse({
            "success": True,
            "order_id": order["id"],
            "amount": order["amount"],
            "currency": order["currency"],
            "key": settings.RAZORPAY_KEY_ID
        })

    except Exception as e:

        logger.exception("create_order failed")

        return JsonResponse({
            "success": False,
            "message": str(e)
        })


def _fulfill_payment_order(payment_order, payment_id):
    """
    Shared finalization path for a paid order: re-checks slot
    availability and saves the booking. Must be called with
    payment_order already locked (select_for_update) inside an atomic
    block, and with payment_order.fulfilled already confirmed False.

    Returns a (success, message) tuple. On failure the payment was
    still captured by Razorpay - the caller is expected to log this
    for manual follow-up/refund since money has already moved.
    """

    check = BookingService.check_booking(payment_order.booking_data)

    if not check["success"]:
        return False, (
            "Payment received, but " + check["message"].lower() +
            " Please contact support for a refund."
        )

    BookingService.save_booking(
        payment_order.user,
        {**payment_order.booking_data, "total": check["total"]}
    )

    payment_order.fulfilled = True
    payment_order.razorpay_payment_id = payment_id
    payment_order.save()

    return True, ""


@login_required(login_url="login")
@require_POST
def verify_payment(request):

    try:
        data = json.loads(request.body)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({
            "success": False,
            "message": "Invalid request."
        }, status=400)

    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": data["razorpay_order_id"],
            "razorpay_payment_id": data["razorpay_payment_id"],
            "razorpay_signature": data["razorpay_signature"],
        })

    except (KeyError, razorpay.errors.SignatureVerificationError):

        return JsonResponse({
            "success": False,
            "message": "Payment verification failed."
        })

    order_id = data["razorpay_order_id"]

    try:
        with transaction.atomic():

            try:
                payment_order = PaymentOrder.objects.select_for_update().get(
                    razorpay_order_id=order_id,
                    user=request.user,
                )
            except PaymentOrder.DoesNotExist:
                return JsonResponse({
                    "success": False,
                    "message": "We couldn't find this order. Please contact support."
                })

            # The webhook may have already fulfilled this order (e.g.
            # if the browser was slow to get back to us) - nothing
            # more to do in that case.
            if payment_order.fulfilled:
                return JsonResponse({"success": True})

            success, message = _fulfill_payment_order(
                payment_order,
                data["razorpay_payment_id"],
            )

            if not success:
                return JsonResponse({"success": False, "message": message})

    except Exception:
        logger.exception("verify_payment failed for order_id=%s", order_id)

        return JsonResponse({
            "success": False,
            "message": (
                "Payment succeeded but we couldn't confirm your booking. "
                "Please contact support."
            )
        }, status=500)

    return JsonResponse({"success": True})


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    """
    Server-to-server source of truth for payment status. The browser
    can always fail to make it back to verify_payment (closed tab,
    dropped network, a payment method that redirects through a bank
    page and never returns) - this webhook confirms the booking
    independently of whatever the browser did.
    """

    body = request.body
    signature = request.headers.get("X-Razorpay-Signature", "")

    try:
        client.utility.verify_webhook_signature(
            body.decode("utf-8"),
            signature,
            settings.RAZORPAY_WEBHOOK_SECRET,
        )
    except razorpay.errors.SignatureVerificationError:
        logger.warning("Razorpay webhook signature verification failed")
        return HttpResponse(status=400)

    event = json.loads(body)

    if event.get("event") != "payment.captured":
        return HttpResponse(status=200)

    payment_entity = event["payload"]["payment"]["entity"]
    order_id = payment_entity["order_id"]
    payment_id = payment_entity["id"]

    try:
        with transaction.atomic():

            payment_order = PaymentOrder.objects.select_for_update().get(
                razorpay_order_id=order_id
            )

            if payment_order.fulfilled:
                return HttpResponse(status=200)

            success, message = _fulfill_payment_order(payment_order, payment_id)

            if not success:
                logger.error(
                    "Webhook: payment %s captured for order %s but could not "
                    "be fulfilled: %s",
                    payment_id, order_id, message
                )

    except PaymentOrder.DoesNotExist:
        logger.warning(
            "Webhook: payment.captured for unknown razorpay_order_id=%s",
            order_id
        )
    except Exception:
        logger.exception("Webhook processing failed for order_id=%s", order_id)
        return HttpResponse(status=500)

    return HttpResponse(status=200)
