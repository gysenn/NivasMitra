import base64
import hashlib
import hmac
import json
import uuid
import requests
from django.db.models import Sum
from decimal import Decimal
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View
from algorithms import filter_properties, rank_properties, recommend_properties
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.http import JsonResponse
from django.db.models import Count, Q
from django.core.paginator import Paginator
from django.utils import timezone
from account.decorators import customer_required
from account.models import UserProfile
from agent_pannel.models import Property
from customer_pannel.models import Favorite, Inquiry,Payment
from admin_pannel.models import Notification
from django.urls import reverse 

def generate_esewa_signature(total_amount, transaction_uuid, product_code):
    message = (
        f"total_amount={total_amount},"
        f"transaction_uuid={transaction_uuid},"
        f"product_code={product_code}"
    )

    secret_key = settings.ESEWA_SECRET_KEY.encode("utf-8")

    signature = hmac.new(
        secret_key,
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()

    return base64.b64encode(signature).decode("utf-8")
def get_customer_badge_counts(user):
    favorites_count = Favorite.objects.filter(customer=user).count()
    inquiries_count = Inquiry.objects.filter(customer=user).count()
    return {
        "favorites_count": favorites_count,
        "inquiries_count": inquiries_count,
    }


@method_decorator(customer_required, name="dispatch")
class CustomerBaseView(View):
    

    def get_badge_counts(self, user):
        return get_customer_badge_counts(user)


class CustomerHomeView(CustomerBaseView):

    def get(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)
        area = request.GET.get("area", "").strip()
        property_type = request.GET.get("property_type", "").strip()
        average_price = request.GET.get("max_price", request.GET.get("average_price", "")).strip()
        category = request.GET.get("category", "").strip()
        max_price = None
        bedrooms = None

        available_properties = Property.objects.filter(status="available").annotate(
            inquiry_count=Count("inquiries", distinct=True),
            favorite_count=Count("favorited_by", distinct=True),
        ).select_related("agent").prefetch_related("gallery_images")

        if area:
            available_properties = available_properties.filter(
                Q(location__icontains=area) | Q(address__icontains=area)
            )
        if property_type:
            available_properties = available_properties.filter(property_type__iexact=property_type)
        if category:
            if category.lower() == "buy":
                available_properties = available_properties.filter(purpose__iexact="Sale")
            elif category.lower() == "rent":
                available_properties = available_properties.filter(purpose__iexact="Rent")
            elif category.lower() in ["home", "house"]:
                available_properties = available_properties.filter(property_type__in=["House", "Villa"])
            elif category.lower() == "apartment":
                available_properties = available_properties.filter(property_type__iexact="Apartment")
            elif category.lower() == "land":
                available_properties = available_properties.filter(property_type__iexact="Land")

        if average_price:
            try:
                max_price = float(average_price.replace(",", "").replace("Rs.", "").strip())
                available_properties = available_properties.filter(price__lte=max_price)
            except ValueError:
                pass
        elif max_price is not None:
            available_properties = available_properties.filter(price__lte=max_price)

        top_listings = rank_properties(
            available_properties,
            location=area,
            property_type=property_type,
            max_price=max_price,
            bedrooms=bedrooms,
            purpose=category if category.lower() in ["rent", "sale"] else "",
        )
        top_listings = top_listings[:10]
        featured_listings = available_properties.filter(is_featured=True).order_by("-created_at")[:8]

        user_fav_ids = set(Favorite.objects.filter(customer=user).values_list("property_id", flat=True))
        total_properties_count = Property.objects.filter(status="available").count()

        context = {
            "page_title": "Find Your Dream Home",
            "top_listings": top_listings,
            "featured_listings": featured_listings,
            "selected_category": category,
            "property_type_options": [
                (value, label, value == property_type)
                for value, label in Property.PROPERTY_TYPES
            ],
            "user_fav_ids": user_fav_ids,
            "total_properties_count": total_properties_count,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/home.html", context)


class CustomerDashboardView(CustomerBaseView):

    def get(self, request):
        user = request.user
        favorites = Favorite.objects.filter(customer=user).select_related("property").order_by("-created_at")
        inquiries = Inquiry.objects.filter(customer=user).select_related("property").order_by("-created_at")

        total_favorites = favorites.count()
        total_inquiries = inquiries.count()
        total_available_homes = Property.objects.filter(status="available").count()

        recent_favorites = favorites[:4]
        recent_inquiries = inquiries[:5]

        context = {
            "page_title": "Customer Dashboard",
            "page_description": f"Welcome back, {user.get_full_name() or user.username}",
            "total_favorites": total_favorites,
            "total_inquiries": total_inquiries,
            "total_available_homes": total_available_homes,
            "recent_favorites": recent_favorites,
            "recent_inquiries": recent_inquiries,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/dashboard.html", context)


class CustomerPropertiesView(CustomerBaseView):

    def get(self, request):
        user = request.user
        search_query = request.GET.get("q", "").strip()
        property_type = request.GET.get("type", "all")
        purpose = request.GET.get("purpose", "all")
        sort_by = request.GET.get("sort", "newest")
        bedrooms = request.GET.get("bedrooms", "").strip()

        all_available_properties = Property.objects.filter(status="available").annotate(
            inquiry_count=Count("inquiries", distinct=True),
            favorite_count=Count("favorited_by", distinct=True),
        ).select_related("agent").prefetch_related("gallery_images")
        profile, _ = UserProfile.objects.get_or_create(user=user)
        recommendation_pool = filter_properties(
            all_available_properties,
            location=profile.preferred_location,
            property_type=profile.preferred_property_type,
            max_price=profile.preferred_max_price,
            bedrooms=None,
            purpose=profile.preferred_purpose,
        )
        has_preferences = any([
            profile.preferred_location,
            profile.preferred_property_type,
            profile.preferred_purpose,
            profile.preferred_max_price is not None,
        ])
        if not recommendation_pool and not has_preferences:
            recommendation_pool = all_available_properties
        recommended_properties = recommend_properties(
            recommendation_pool,
            location=profile.preferred_location,
            property_type=profile.preferred_property_type,
            max_price=profile.preferred_max_price,
            bedrooms=None,
            purpose=profile.preferred_purpose,
        )[:6]
        properties = all_available_properties

        if property_type and property_type != "all":
            properties = properties.filter(property_type=property_type)

        if purpose and purpose != "all":
            properties = properties.filter(purpose=purpose)

        if search_query:
            properties = properties.filter(
                Q(title__icontains=search_query)
                | Q(location__icontains=search_query)
                | Q(address__icontains=search_query)
                | Q(property_code__icontains=search_query)
            )

        max_price = request.GET.get("max_price", "").strip()
        if max_price:
            try:
                properties = properties.filter(price__lte=float(max_price.replace(",", "").replace("Rs.", "").strip()))
            except ValueError:
                pass

        if bedrooms:
            try:
                properties = properties.filter(bedrooms__gte=int(bedrooms))
            except ValueError:
                bedrooms = ""

        if sort_by == "price_asc":
            properties = properties.order_by("price")
        elif sort_by == "price_desc":
            properties = properties.order_by("-price")
        else:
            properties = properties.order_by("-created_at")

        # Get list of favorited property IDs by this customer
        user_fav_ids = set(Favorite.objects.filter(customer=user).values_list("property_id", flat=True))
        page_obj = Paginator(properties, 6).get_page(request.GET.get("page", 1))

        context = {
            "page_title": "Explore Properties",
            "page_description": "Browse verified houses, apartments, and land available in Nepal",
            "properties": page_obj,
            "page_obj": page_obj,
            "recommended_properties": recommended_properties,
            "user_fav_ids": user_fav_ids,
            "search_query": search_query,
            "max_price": max_price,
            "bedrooms": bedrooms,
            "has_filters": bool(
                search_query or bedrooms or max_price or property_type != "all" or purpose != "all"
            ),
            "selected_type": property_type,
            "selected_purpose": purpose,
            "selected_sort": sort_by,
            "property_type_options": [
                (value, label, value == property_type)
                for value, label in Property.PROPERTY_TYPES
            ],
            "purpose_options": [
                (value, label, value == purpose)
                for value, label in Property.PURPOSE_CHOICES
            ],
            "sort_options": [
                ("newest", "Newest First", sort_by == "newest"),
                ("price_asc", "Price: Low to High", sort_by == "price_asc"),
                ("price_desc", "Price: High to Low", sort_by == "price_desc"),
            ],
            "property_types": Property.PROPERTY_TYPES,
            "purpose_choices": Property.PURPOSE_CHOICES,
            "total_results": properties.count(),
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/properties.html", context)


class CustomerFavoritesView(CustomerBaseView):

    def get(self, request):
        user = request.user
        favorites = Favorite.objects.filter(customer=user).select_related("property", "property__agent").order_by("-created_at")

        context = {
            "page_title": "My Saved Homes",
            "page_description": "Properties you have bookmarked for quick access",
            "favorites": favorites,
            "total_favorites": favorites.count(),
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/favorites.html", context)


class CustomerToggleFavoriteView(CustomerBaseView):

    def _toggle(self, request, property_id):
        user = request.user
        property_obj = get_object_or_404(Property, id=property_id)

        fav = Favorite.objects.filter(customer=user, property=property_obj).first()
        if fav:
            fav.delete()
            is_favorited = False
            messages.info(request, f"Removed '{property_obj.title}' from your saved homes.")
        else:
            Favorite.objects.create(customer=user, property=property_obj)
            is_favorited = True
            messages.success(request, f"Saved '{property_obj.title}' to your favorites!")

        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse({
                "favorited": is_favorited,
                "total_favorites": Favorite.objects.filter(customer=user).count(),
            })

        return redirect(request.META.get("HTTP_REFERER", "customer_properties"))

    def get(self, request, property_id):
        return self._toggle(request, property_id)

    def post(self, request, property_id):
        return self._toggle(request, property_id)


class CustomerInquiriesView(CustomerBaseView):

    def get(self, request):
        user = request.user
        status_filter = request.GET.get("status", "all")
        inquiries = Inquiry.objects.filter(customer=user).select_related("property", "property__agent").order_by("-created_at")

        if status_filter and status_filter != "all":
            inquiries = inquiries.filter(status=status_filter)

        all_inqs = Inquiry.objects.filter(customer=user)

        context = {
            "page_title": "My Inquiries",
            "page_description": "Track inquiries you have sent to real estate agents",
            "inquiries": inquiries,
            "selected_status": status_filter,
            "total_count": all_inqs.count(),
            "pending_count": all_inqs.filter(status="pending").count(),
            "replied_count": all_inqs.filter(status="replied").count(),
            "closed_count": all_inqs.filter(status="closed").count(),
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/inquiries.html", context)


class CustomerReplyInquiryView(CustomerBaseView):

    def get(self, request, pk):
        return redirect("customer_inquiries")

    def post(self, request, pk):
        user = request.user
        inquiry = get_object_or_404(Inquiry, pk=pk, customer=user)
        followup = request.POST.get("customer_reply", "").strip()
        if followup:
            inquiry.customer_reply = followup
            inquiry.customer_replied_at = timezone.now()
            inquiry.save()

            # Notify the agent who owns this listing
            Notification.objects.create(
                user=inquiry.property.agent,
                title=f"Customer Follow-up on {inquiry.property.title}",
                message=f"{user.get_full_name() or user.username} replied: {followup[:120]}",
                notification_type="inquiry",
            )
            messages.success(request, "Your follow-up reply has been sent to the agent.")
        else:
            messages.error(request, "Reply message cannot be empty.")
        return redirect("customer_inquiries")


class CustomerProfileView(CustomerBaseView):

    def get(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)
        context = {
            "page_title": "My Profile",
            "page_description": "Manage your customer account information",
            "profile": profile,
            "property_type_options": [
                (value, label, value == profile.preferred_property_type)
                for value, label in Property.PROPERTY_TYPES
            ],
            "preferred_is_sale": profile.preferred_purpose == "Sale",
            "preferred_is_rent": profile.preferred_purpose == "Rent",
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/profile.html", context)

    def post(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)

        if request.POST.get("action") == "update_preferences":
            profile.preferred_location = request.POST.get("preferred_location", "").strip()
            profile.preferred_property_type = request.POST.get("preferred_property_type", "").strip()
            profile.preferred_purpose = request.POST.get("preferred_purpose", "").strip()

            max_price = request.POST.get("preferred_max_price", "").strip()
            try:
                profile.preferred_max_price = float(max_price) if max_price else None
            except ValueError:
                profile.preferred_max_price = None

            profile.preferred_bedrooms = None
            profile.save()
            messages.success(request, "Property preferences saved successfully.")
            return redirect("customer_profile")

        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        full_name = request.POST.get("full_name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        username = request.POST.get("username", "").strip()

        if full_name and not (first_name or last_name):
            parts = full_name.split(" ", 1)
            first_name = parts[0]
            last_name = parts[1] if len(parts) > 1 else ""

        if first_name:
            user.first_name = first_name
        if last_name:
            user.last_name = last_name
        if email:
            user.email = email
        if username and not User.objects.filter(username=username).exclude(pk=user.pk).exists():
            user.username = username
        user.save()

        profile.phone_number = phone
        if "profile_picture" in request.FILES:
            profile.profile_picture = request.FILES["profile_picture"]
        profile.save()

        messages.success(request, "Profile updated successfully.")
        return redirect("customer_profile")
class CustomerSettingsView(CustomerBaseView):

    def get(self, request):
        context = {
            "page_title": "Account Settings",
            "page_description": "Manage login credentials and password",
            "error": None,
        }
        context.update(self.get_badge_counts(request.user))
        return render(request, "customer_pannel/settings.html", context)

    def post(self, request):
        user = request.user
        error = None
        action = request.POST.get("action")

        if action == "change_password":
            current_pwd = request.POST.get("current_password", "")
            new_pwd = request.POST.get("new_password", "")
            confirm_pwd = request.POST.get("confirm_password", "")

            if not user.check_password(current_pwd):
                error = "Current password is incorrect."
            elif len(new_pwd) < 6:
                error = "New password must be at least 6 characters long."
            elif new_pwd != confirm_pwd:
                error = "New passwords do not match."
            else:
                user.set_password(new_pwd)
                user.save()
                update_session_auth_hash(request, user)
                messages.success(request, "Password changed successfully.")
                return redirect("customer_settings")

        elif action == "update_account":
            username = request.POST.get("username", "").strip()
            email = request.POST.get("email", "").strip()

            if not username or not email:
                error = "Username and email cannot be blank."
            elif User.objects.filter(username=username).exclude(pk=user.pk).exists():
                error = "Username is already in use."
            elif User.objects.filter(email=email).exclude(pk=user.pk).exists():
                error = "Email address is already in use."
            else:
                user.username = username
                user.email = email
                user.save()
                messages.success(request, "Account information updated successfully.")
                return redirect("customer_settings")

        context = {
            "page_title": "Account Settings",
            "page_description": "Manage login credentials and password",
            "error": error,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "customer_pannel/settings.html", context)

class CustomerPaymentFormView(CustomerBaseView):

    def get(self, request, pk):

        user = request.user

        property = get_object_or_404(
            Property,
            pk=pk
        )

        profile = UserProfile.objects.filter(
            user=user
        ).first()

        phone_number = (
            profile.phone_number
            if profile
            else ""
        )

        context = {

            "page_title":
                "Payment Details",

            "page_description":
                "Enter your details to continue with payment",

            "property":
                property,

            "full_name":
                user.get_full_name(),

            "email":
                user.email,

            "phone_number":
                phone_number,

            "error":
                None,
        }

        context.update(
            self.get_badge_counts(user)
        )

        return render(
            request,
            "customer_pannel/payment_form.html",
            context
        )

    def post(self, request, pk):

        property = get_object_or_404(
            Property,
            pk=pk
        )

        payment_method = request.POST.get(
            "payment_method"
        )

        print(
            "PAYMENT METHOD:",
            payment_method
        )

        # CHECK PAYMENT METHOD==

        if payment_method not in [
            "esewa",
            "khalti"
        ]:

            messages.error(
                request,
                "Please select a valid payment method."
            )

            return redirect(
                "payment_form",
                pk=property.pk
            )

        # CHECK PROPERTY STATUS

        if property.status != "available":

            messages.error(
                request,
                "This property is not available for payment."
            )

            return redirect(
                "property_detail",
                pk=property.pk
            )

        # PAYMENT AMOUNT

        amount = property.price

        # CREATE PAYMENT

        payment = Payment.objects.create(

            customer=request.user,

            property=property,

            amount=amount,

            payment_method=payment_method,

            status="pending"
        )

        # ESEWA

        if payment_method == "esewa":

            return redirect(
                "esewa_payment",
                pk=payment.pk
            )

        # KHALTI

        elif payment_method == "khalti":

            return redirect(
                "khalti_payment",
                pk=payment.pk
            )


class EsewaPaymentView(CustomerBaseView): 
    def get(self, request, pk): 
        payment = get_object_or_404( Payment, pk=pk, customer=request.user, payment_method="esewa", status="pending" ) 
        # Generate unique transaction UUID 
        transaction_uuid = f"NM-{uuid.uuid4().hex[:20]}" 
        payment.transaction_uuid = transaction_uuid 
        payment.save(update_fields=["transaction_uuid"]) 
        amount = payment.amount 
        # For your current setup, amount is the total payment amount 
        total_amount = amount 
        product_code = settings.ESEWA_PRODUCT_CODE 
        signature = generate_esewa_signature( total_amount, transaction_uuid, product_code ) 
        success_url = request.build_absolute_uri( reverse("esewa_success") ) 
        failure_url = request.build_absolute_uri( reverse("esewa_failure") ) 
        context = { "payment_url": settings.ESEWA_PAYMENT_URL, 
                    "amount": amount, 
                    "tax_amount": Decimal("0"),
                    "total_amount": total_amount, 
                    "transaction_uuid": transaction_uuid, 
                    "product_code": product_code, 
                    "product_service_charge": Decimal("0"), 
                    "product_delivery_charge": Decimal("0"), 
                    "success_url": success_url, 
                    "failure_url": failure_url, 
                    "signed_field_names": ( "total_amount," "transaction_uuid," "product_code" ), "signature": signature, } 
        return render( request, "customer_pannel/esewa_payment.html", context ) 

def esewa_success(request):

    encoded_data = request.GET.get("data")

    if not encoded_data:
        messages.error(
            request,
            "Invalid eSewa response."
        )
        return redirect("customer_dashboard")

    try:
        decoded_data = base64.b64decode(
            encoded_data
        ).decode("utf-8")

        response_data = json.loads(
            decoded_data
        )

    except (ValueError, json.JSONDecodeError):
        messages.error(
            request,
            "Unable to process eSewa response."
        )
        return redirect("customer_dashboard")

    transaction_uuid = response_data.get("transaction_uuid")
    transaction_code = response_data.get("transaction_code")
    total_amount = response_data.get("total_amount")
    product_code = response_data.get("product_code")

    payment = get_object_or_404(
        Payment,
        transaction_uuid=transaction_uuid,
        payment_method="esewa"
    )

    # Check product code
    if product_code != settings.ESEWA_PRODUCT_CODE:
        payment.status = "failed"
        payment.save(update_fields=["status"])

        messages.error(
            request,
            "Invalid eSewa product code."
        )
        return redirect("customer_dashboard")

    # Check payment amount
    try:
        response_amount = Decimal(
            str(total_amount)
        )

    except (ValueError, TypeError):
        payment.status = "failed"
        payment.save(update_fields=["status"])

        messages.error(
            request,
            "Invalid payment amount."
        )
        return redirect("customer_dashboard")

    if response_amount != payment.amount:
        payment.status = "failed"
        payment.save(update_fields=["status"])

        messages.error(
            request,
            "Payment amount does not match."
        )
        return redirect("customer_dashboard")

    # Verify eSewa signature
    signed_field_names = response_data.get(
        "signed_field_names"
    )

    received_signature = response_data.get(
        "signature"
    )

    if not signed_field_names or not received_signature:
        payment.status = "failed"
        payment.save(update_fields=["status"])

        messages.error(
            request,
            "Invalid eSewa signature."
        )
        return redirect("customer_dashboard")

    message_parts = []

    for field in signed_field_names.split(","):
        message_parts.append(
            f"{field}={response_data.get(field)}"
        )

    message = ",".join(message_parts)

    expected_signature = base64.b64encode(
        hmac.new(
            settings.ESEWA_SECRET_KEY.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256
        ).digest()
    ).decode("utf-8")

    if not hmac.compare_digest(
        received_signature,
        expected_signature
    ):
        payment.status = "failed"
        payment.save(update_fields=["status"])

        messages.error(
            request,
            "eSewa response verification failed."
        )
        return redirect("customer_dashboard")

    # Verify transaction with eSewa
    try:

        verification_response = requests.get(
            settings.ESEWA_STATUS_URL,
            params={
                "product_code": settings.ESEWA_PRODUCT_CODE,
                "total_amount": str(payment.amount),
                "transaction_uuid": payment.transaction_uuid,
            },
            timeout=15
        )

        verification_response.raise_for_status()

        verification_data = (
            verification_response.json()
        )

    except (
        requests.RequestException,
        ValueError
    ):
        messages.error(
            request,
            "Unable to verify payment with eSewa."
        )
        return redirect("customer_dashboard")

    verified_status = verification_data.get(
        "status"
    )

    # Payment successful
    if verified_status == "COMPLETE":

        # Update payment
        payment.status = "success"
        payment.transaction_code = transaction_code

        payment.save(
            update_fields=[
                "status",
                "transaction_code"
            ]
        )

        # --------------------------------
        # UPDATE PROPERTY STATUS
        # --------------------------------

        property = payment.property

        if property.purpose == "Sale":

            property.status = "sold"

        elif property.purpose == "Rent":

            property.status = "rented"

        property.save(
            update_fields=["status"]
        )

        messages.success(
            request,
            "eSewa payment completed successfully."
        )

        return redirect(
            "payment_success",
            pk=payment.pk
        )

    # Payment was not successful
    payment.status = "failed"

    payment.save(
        update_fields=["status"]
    )

    messages.error(
        request,
        f"eSewa payment status: {verified_status}"
    )

    return redirect(
        "payment_failed",
        pk=payment.pk
    )


def esewa_failure(request):

    transaction_uuid = request.GET.get(
        "transaction_uuid"
    )

    if transaction_uuid:

        payment = Payment.objects.filter(
            transaction_uuid=transaction_uuid,
            payment_method="esewa"
        ).first()

        if payment:

            payment.status = "failed"

            payment.save(
                update_fields=["status"]
            )

    messages.error(
        request,
        "eSewa payment was cancelled or failed."
    )

    return redirect(
        "customer_dashboard"
    )

def payment_success(request, pk):

    payment = get_object_or_404(
        Payment,
        pk=pk,
        customer=request.user,
        status="success"
    )

    context = {
        "payment": payment,
        "property": payment.property,
    }

    context.update(
        CustomerBaseView().get_badge_counts(
            request.user
        )
    )

    return render(
        request,
        "customer_pannel/payment_success.html",
        context
    )

def payment_failed(request, pk):

    payment = get_object_or_404(
        Payment,
        pk=pk,
        customer=request.user
    )

    context = {
        "payment": payment,
        "property": payment.property,
    }

    context.update(
        CustomerBaseView().get_badge_counts(
            request.user
        )
    )

    return render(
        request,
        "customer_pannel/payment_failed.html",
        context
    )


# KHALTI PAYMENT

class KhaltiPaymentView(CustomerBaseView):

    def get(self, request, pk):

        payment = get_object_or_404(

            Payment,

            pk=pk,

            customer=request.user,

            payment_method="khalti",

            status="pending"
        )

        # CONVERT RUPEES TO PAISA

        amount_paisa = int(
            payment.amount * Decimal("100")
        )

        # CUSTOMER INFORMATION

        customer_name = (
            request.user.get_full_name()
            or request.user.username
        )

        profile = UserProfile.objects.filter(
            user=request.user
        ).first()

        phone_number = (
            profile.phone_number
            if profile
            else ""
        )

        # KHALTI PAYLOAD

        payload = {

            "return_url":
                request.build_absolute_uri(
                    reverse(
                        "khalti_success"
                    )
                ),

            "website_url":
                request.build_absolute_uri(
                    "/"
                ),

            "amount":
                amount_paisa,

            "purchase_order_id":
                f"NM-{payment.pk}",

            "purchase_order_name":
                payment.property.title,

            "customer_info": {

                "name":
                    customer_name,

                "email":
                    request.user.email,

                "phone":
                    phone_number,
            },
        }

        # KHALTI HEADERS

        headers = {

            "Authorization":
                f"Key {settings.KHALTI_SECRET_KEY}",

            "Content-Type":
                "application/json",
        }

        # INITIATE KHALTI PAYMENT

        try:

            response = requests.post(

                settings.KHALTI_INITIATE_URL,

                json=payload,

                headers=headers,

                timeout=15
            )

            print(
                "KHALTI STATUS:",
                response.status_code
            )

            print(
                "KHALTI RESPONSE:",
                response.text
            )

            response.raise_for_status()

            data = response.json()

        except requests.RequestException as e:

            print(
                "KHALTI REQUEST ERROR:",
                e
            )

            messages.error(
                request,
                "Khalti payment could not be initiated."
            )

            return redirect(
                "payment_form",
                pk=payment.property.pk
            )

        except ValueError as e:

            print(
                "KHALTI JSON ERROR:",
                e
            )

            messages.error(
                request,
                "Invalid response received from Khalti."
            )

            return redirect(
                "payment_form",
                pk=payment.property.pk
            )

        # GET KHALTI RESPONSE VALUES

        pidx = data.get(
            "pidx"
        )

        payment_url = data.get(
            "payment_url"
        )

        if not pidx or not payment_url:

            messages.error(
                request,
                "Khalti payment could not be initiated."
            )

            return redirect(
                "payment_form",
                pk=payment.property.pk
            )

        # SAVE PIDX

        payment.transaction_uuid = pidx

        payment.save(
            update_fields=[
                "transaction_uuid"
            ]
        )

        # REDIRECT TO KHALTI

        return redirect(
            payment_url
        )


# KHALTI SUCCESS

def khalti_success(request):

    pidx = request.GET.get(
        "pidx"
    )

    if not pidx:

        messages.error(
            request,
            "Invalid Khalti response."
        )

        return redirect(
            "customer_dashboard"
        )

    # FIND PAYMENT

    payment = get_object_or_404(

        Payment,

        transaction_uuid=pidx,

        payment_method="khalti",

        customer=request.user
    )

    # KHALTI HEADERS

    headers = {

        "Authorization":
            f"Key {settings.KHALTI_SECRET_KEY}",

        "Content-Type":
            "application/json",
    }

    # VERIFY PAYMENT

    try:

        response = requests.post(

            settings.KHALTI_LOOKUP_URL,

            json={
                "pidx": pidx
            },

            headers=headers,

            timeout=15
        )

        response.raise_for_status()

        data = response.json()

    except (
        requests.RequestException,
        ValueError
    ):

        messages.error(
            request,
            "Unable to verify payment with Khalti."
        )

        return redirect(
            "customer_dashboard"
        )

    # GET KHALTI STATUS

    status = data.get(
        "status"
    )

    total_amount_paisa = data.get(
        "total_amount"
    )

    expected_amount_paisa = int(
        payment.amount * Decimal("100")
    )

    # SUCCESSFUL PAYMENT

    if (
        status == "Completed"
        and total_amount_paisa
        == expected_amount_paisa
    ):

        payment.status = "success"

        payment.transaction_code = (
            data.get(
                "transaction_id"
            )
        )

        payment.save(
            update_fields=[
                "status",
                "transaction_code"
            ]
        )

        # UPDATE PROPERTY STATUS

        property = payment.property

        if property.purpose == "Sale":

            property.status = "sold"

        elif property.purpose == "Rent":

            property.status = "rented"

        property.save(
            update_fields=[
                "status"
            ]
        )

        messages.success(
            request,
            "Khalti payment completed successfully."
        )

        return redirect(
            "payment_success",
            pk=payment.pk
        )

    # PAYMENT FAILED

    payment.status = "failed"

    payment.save(
        update_fields=[
            "status"
        ]
    )

    messages.error(
        request,
        f"Khalti payment status: {status}"
    )

    return redirect(
        "payment_failed",
        pk=payment.pk
    )


# KHALTI FAILURE

def khalti_failure(request):

    pidx = request.GET.get(
        "pidx"
    )

    if pidx:

        payment = Payment.objects.filter(

            transaction_uuid=pidx,

            payment_method="khalti",

            customer=request.user

        ).first()

        if payment:

            payment.status = "failed"

            payment.save(
                update_fields=[
                    "status"
                ]
            )

    messages.error(
        request,
        "Khalti payment was cancelled or failed."
    )

    return redirect(
        "customer_dashboard"
    )

def payment_report(request):

    payments = Payment.objects.filter(
        customer=request.user
    ).select_related(
        "property"
    ).order_by(
        "-created_at"
    )

    successful = payments.filter(
        status="success"
    )

    total_payments = payments.count()

    successful_payments = successful.count()

    total_amount = successful.aggregate(
        total=Sum("amount")
    )["total"] or 0

    esewa_count = successful.filter(
        payment_method="esewa"
    ).count()

    esewa_amount = successful.filter(
        payment_method="esewa"
    ).aggregate(
        total=Sum("amount")
    )["total"] or 0

    khalti_count = successful.filter(
        payment_method="khalti"
    ).count()

    khalti_amount = successful.filter(
        payment_method="khalti"
    ).aggregate(
        total=Sum("amount")
    )["total"] or 0

    context = {
        "payments": payments,
        "total_payments": total_payments,
        "successful_payments": successful_payments,
        "total_amount": total_amount,
        "esewa_count": esewa_count,
        "esewa_amount": esewa_amount,
        "khalti_count": khalti_count,
        "khalti_amount": khalti_amount,
    }

    context.update(
        CustomerBaseView().get_badge_counts(
            request.user
        )
    )

    return render(
        request,
        "customer_pannel/payment_report.html",
        context
    )