import json
import razorpay

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from booking.services import BookingService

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

        amount = int(data["amount"])

        order = client.order.create({
            "amount": amount * 100,
            "currency": "INR",
            "payment_capture": 1
        })

        return JsonResponse({
            "success": True,
            "order_id": order["id"],
            "amount": order["amount"],
            "currency": order["currency"],
            "key": settings.RAZORPAY_KEY_ID
        })

    except Exception as e:

        return JsonResponse({
            "success": False,
            "message": str(e)
        })


@login_required(login_url="login")
@require_POST
def verify_payment(request):

    data = json.loads(request.body)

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

    booking = data.get("booking", {})

    # Re-check availability: the slot could have been taken by someone
    # else while this user was in the Razorpay checkout modal.
    check = BookingService.check_booking(booking)

    if not check["success"]:

        return JsonResponse({
            "success": False,
            "message": (
                "Payment received, but " + check["message"].lower() +
                " Please contact support for a refund."
            )
        })

    BookingService.save_booking(
        request.user,
        {**booking, "total": check["total"]}
    )

    return JsonResponse({"success": True})