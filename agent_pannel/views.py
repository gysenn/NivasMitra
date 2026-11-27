from django.shortcuts import render, redirect, get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.models import User
from django.db.models import Count, Q, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone
from account.decorators import agent_required
from account.models import UserProfile
from agent_pannel.models import Property, PropertyImage
from customer_pannel.models import Inquiry
from admin_pannel.models import Notification


def get_agent_badge_counts(user):
    pending_inquiries_count = Inquiry.objects.filter(property__agent=user, status="pending").count()
    unread_notifications_count = Notification.objects.filter(user=user, is_read=False).count()
    return {
        "pending_inquiries_count": pending_inquiries_count,
        "unread_notifications_count": unread_notifications_count,
    }


@method_decorator(agent_required, name="dispatch")
class AgentBaseView(View):


    def get_badge_counts(self, user):
        return get_agent_badge_counts(user)


class AgentDashboardView(AgentBaseView):

    def get(self, request):
        user = request.user
        own_properties = Property.objects.filter(agent=user)

        total_properties = own_properties.count()
        available_properties = own_properties.filter(status="available").count()
        pending_properties = own_properties.filter(status="pending").count()
        sold_properties = own_properties.filter(status="sold").count()
        rented_properties = own_properties.filter(status="rented").count()
        status_chart = [
            {"label": "Available", "value": available_properties, "color": "#22c55e"},
            {"label": "Pending", "value": pending_properties, "color": "#f59e0b"},
            {"label": "Sold", "value": sold_properties, "color": "#3b82f6"},
            {"label": "Rented", "value": rented_properties, "color": "#8b5cf6"},
        ]
        for item in status_chart:
            item["percent"] = round(item["value"] / max(total_properties, 1) * 100)
        purpose_chart = [
            {
                "label": "For Sale",
                "value": own_properties.filter(purpose="Sale").count(),
                "color": "#2563eb",
            },
            {
                "label": "For Rent",
                "value": own_properties.filter(purpose="Rent").count(),
                "color": "#14b8a6",
            },
        ]
        for item in purpose_chart:
            item["percent"] = round(item["value"] / max(total_properties, 1) * 100)

        inquiries = Inquiry.objects.filter(property__agent=user)
        total_inquiries = inquiries.count()

        recent_properties = own_properties.order_by("-created_at")[:6]
        recent_inquiries = inquiries.select_related("property").order_by("-created_at")[:5]

        context = {
            "page_title": "Agent Dashboard",
            "page_description": f"Welcome back, {user.get_full_name() or user.username}",
            "total_properties": total_properties,
            "available_properties": available_properties,
            "pending_properties": pending_properties,
            "sold_properties": sold_properties,
            "rented_properties": rented_properties,
            "status_chart": status_chart,
            "purpose_chart": purpose_chart,
            "total_inquiries": total_inquiries,
            "recent_properties": recent_properties,
            "recent_inquiries": recent_inquiries,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/dashboard.html", context)


class AgentSalesRentalsView(AgentBaseView):

    def get(self, request):
        own_properties = Property.objects.filter(agent=request.user)
        sold_properties = own_properties.filter(status="sold").order_by("-updated_at")
        rented_properties = own_properties.filter(status="rented").order_by("-updated_at")

        monthly_rows = own_properties.filter(status__in=["sold", "rented"]).annotate(
            month=TruncMonth("updated_at")
        ).values("month", "status").annotate(total=Count("id")).order_by("-month")

        monthly_totals = {}
        for row in monthly_rows:
            month = row["month"]
            if month not in monthly_totals:
                monthly_totals[month] = {"sold": 0, "rented": 0}
            monthly_totals[month][row["status"]] = row["total"]

        monthly_activity = [
            {
                "label": month.strftime("%B %Y"),
                "sold": totals["sold"],
                "rented": totals["rented"],
            }
            for month, totals in monthly_totals.items()
        ]

        context = {
            "page_title": "My Sales and Rentals",
            "page_description": "Track your properties currently sold or rented",
            "sold_properties": sold_properties,
            "rented_properties": rented_properties,
            "sold_count": sold_properties.count(),
            "rented_count": rented_properties.count(),
            "monthly_activity": monthly_activity,
        }
        context.update(self.get_badge_counts(request.user))
        return render(request, "agent_pannel/sales_rentals.html", context)


class AgentPropertiesView(AgentBaseView):

    def get(self, request):
        user = request.user
        status_filter = request.GET.get("status", "all")
        search_query = request.GET.get("q", "").strip()
        property_type = request.GET.get("type", "all")

        properties = Property.objects.filter(agent=user).order_by("-created_at")

        if status_filter and status_filter != "all":
            properties = properties.filter(status=status_filter)

        if property_type and property_type != "all":
            properties = properties.filter(property_type=property_type)

        if search_query:
            properties = properties.filter(
                Q(title__icontains=search_query)
                | Q(location__icontains=search_query)
                | Q(property_code__icontains=search_query)
            )

        all_own = Property.objects.filter(agent=user)

        context = {
            "page_title": "My Properties",
            "page_description": "Manage your real estate listings, status, and details",
            "properties": properties,
            "selected_status": status_filter,
            "search_query": search_query,
            "selected_type": property_type,
            "property_types": Property.PROPERTY_TYPES,
            "total_count": all_own.count(),
            "available_count": all_own.filter(status="available").count(),
            "pending_count": all_own.filter(status="pending").count(),
            "sold_count": all_own.filter(status="sold").count(),
            "rented_count": all_own.filter(status="rented").count(),
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/properties.html", context)


class AgentAddPropertyView(AgentBaseView):

    def get(self, request):
        context = {
            "page_title": "Add New Property",
            "page_description": "List a new property for sale or rent on NivasMitra",
            "property_types": Property.PROPERTY_TYPES,
            "purpose_choices": Property.PURPOSE_CHOICES,
            "error": None,
        }
        context.update(self.get_badge_counts(request.user))
        return render(request, "agent_pannel/add_property.html", context)

    def post(self, request):
        user = request.user
        error = None

        title = request.POST.get("title", "").strip()
        property_type = request.POST.get("property_type", "").strip()
        purpose = request.POST.get("purpose", "Sale").strip()
        price = request.POST.get("price", "").strip()
        location = request.POST.get("location", "").strip()
        address = request.POST.get("address", "").strip()
        bedrooms = request.POST.get("bedrooms", "0").strip()
        halls = request.POST.get("halls", "0").strip()
        kitchens = request.POST.get("kitchens", "0").strip()
        area = request.POST.get("area", "0").strip()
        description = request.POST.get("description", "").strip()
        feature_requested = bool(request.POST.get("is_featured"))
        image = request.FILES.get("image")

        if not title or not price or not location or not property_type:
            error = "Title, Property Type, Price, and Location are required."
        else:
            try:
                price_val = float(price)
                bed_val = int(bedrooms) if bedrooms else 0
                hall_val = int(halls) if halls else 0
                kitchen_val = int(kitchens) if kitchens else 0
                area_val = int(area) if area else 0

                if price_val <= 0:
                    error = "Price must be greater than 0."
                    raise ValueError("Price must be greater than 0.")
                if bed_val < 0 or hall_val < 0 or kitchen_val < 0 or area_val < 0:
                    error = "Bedrooms, halls, kitchens, and area must be zero or greater."
                    raise ValueError("Bedrooms, halls, kitchens, and area must be zero or greater.")

                property_obj = Property.objects.create(
                    agent=user,
                    title=title,
                    property_type=property_type,
                    purpose=purpose,
                    price=price_val,
                    location=location,
                    address=address,
                    bedrooms=bed_val,
                    halls=hall_val,
                    kitchens=kitchen_val,
                    area=area_val,
                    description=description,
                    is_featured=False,
                    featured_request_status="pending" if feature_requested else "none",
                    status="pending",
                    image=image,
                )

                # Handle gallery images
                gallery_files = request.FILES.getlist("gallery_images")
                for f in gallery_files:
                    PropertyImage.objects.create(property=property_obj, image=f)

                # Send Admin Notification
                Notification.objects.create(
                    title="New Property Submitted for Review",
                    message=f"Agent '{user.username}' submitted '{title}' ({property_obj.property_code}) for approval.",
                    notification_type="property",
                )

                messages.success(request, f"Property '{title}' created and submitted for admin review.")
                return redirect("agent_properties")
            except (ValueError, TypeError):
                if not error:
                    error = "Please enter valid numeric values for price, bedrooms, halls, kitchens, and area."

        context = {
            "page_title": "Add New Property",
            "page_description": "List a new property for sale or rent on NivasMitra",
            "property_types": Property.PROPERTY_TYPES,
            "purpose_choices": Property.PURPOSE_CHOICES,
            "error": error,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/add_property.html", context)


class AgentEditPropertyView(AgentBaseView):

    def get(self, request, pk):
        user = request.user
        property_obj = get_object_or_404(Property, pk=pk, agent=user)
        gallery_images = property_obj.gallery_images.all()

        context = {
            "page_title": "Edit Property",
            "page_description": f"Update details for {property_obj.property_code}",
            "property": property_obj,
            "gallery_images": gallery_images,
            "property_types": Property.PROPERTY_TYPES,
            "purpose_choices": Property.PURPOSE_CHOICES,
            "status_choices": Property.STATUS_CHOICES,
            "error": None,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/edit_property.html", context)

    def post(self, request, pk):
        user = request.user
        property_obj = get_object_or_404(Property, pk=pk, agent=user)
        error = None

        title = request.POST.get("title", "").strip()
        property_type = request.POST.get("property_type", "").strip()
        purpose = request.POST.get("purpose", "").strip()
        price = request.POST.get("price", "").strip()
        location = request.POST.get("location", "").strip()
        address = request.POST.get("address", "").strip()
        bedrooms = request.POST.get("bedrooms", "0").strip()
        halls = request.POST.get("halls", "0").strip()
        kitchens = request.POST.get("kitchens", "0").strip()
        area = request.POST.get("area", "0").strip()
        description = request.POST.get("description", "").strip()
        status = request.POST.get("status", property_obj.status).strip()
        feature_requested = bool(request.POST.get("is_featured"))

        if not title or not price or not location or not property_type:
            error = "Title, Property Type, Price, and Location are required."
        else:
            try:
                property_obj.title = title
                property_obj.property_type = property_type
                property_obj.purpose = purpose
                property_obj.price = float(price)
                property_obj.location = location
                property_obj.address = address
                property_obj.bedrooms = int(bedrooms) if bedrooms else 0
                property_obj.halls = int(halls) if halls else 0
                property_obj.kitchens = int(kitchens) if kitchens else 0
                property_obj.area = int(area) if area else 0

                if property_obj.price <= 0:
                    error = "Price must be greater than 0."
                    raise ValueError("Price must be greater than 0.")
                if property_obj.bedrooms < 0 or property_obj.halls < 0 or property_obj.kitchens < 0 or property_obj.area < 0:
                    error = "Bedrooms, Halls, Kitchens, and area must be zero or greater."
                    raise ValueError("Bedrooms, Halls, Kitchens, and area must be zero or greater.")

                property_obj.description = description
                if feature_requested and not property_obj.is_featured:
                    property_obj.featured_request_status = "pending"
                elif not feature_requested and property_obj.featured_request_status == "pending":
                    property_obj.featured_request_status = "none"

                # Agent can update status to available, sold, rented (cannot self-approve if rejected/pending)
                if property_obj.status in ["available", "rented", "sold"]:
                    if status in ["available", "rented", "sold"]:
                        property_obj.status = status

                if "image" in request.FILES:
                    property_obj.image = request.FILES["image"]

                property_obj.save()

                # Add new gallery images if provided
                gallery_files = request.FILES.getlist("gallery_images")
                for f in gallery_files:
                    PropertyImage.objects.create(property=property_obj, image=f)

                messages.success(request, f"Property '{property_obj.title}' updated successfully.")
                return redirect("agent_properties")
            except (ValueError, TypeError):
                if not error:
                    error = "Please enter valid numeric values for price, bedrooms, Halls, Kitchens, and area."

        gallery_images = property_obj.gallery_images.all()

        context = {
            "page_title": "Edit Property",
            "page_description": f"Update details for {property_obj.property_code}",
            "property": property_obj,
            "gallery_images": gallery_images,
            "property_types": Property.PROPERTY_TYPES,
            "purpose_choices": Property.PURPOSE_CHOICES,
            "status_choices": Property.STATUS_CHOICES,
            "error": error,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/edit_property.html", context)


class AgentDeletePropertyView(AgentBaseView):

    def _delete(self, request, pk):
        user = request.user
        property_obj = get_object_or_404(Property, pk=pk, agent=user)
        title = property_obj.title
        property_obj.delete()
        messages.success(request, f"Property '{title}' was deleted.")
        return redirect("agent_properties")

    def get(self, request, pk):
        return self._delete(request, pk)

    def post(self, request, pk):
        return self._delete(request, pk)


class AgentInquiriesView(AgentBaseView):

    def get(self, request):
        user = request.user
        status_filter = request.GET.get("status", "all")
        search_query = request.GET.get("q", "").strip()

        inquiries = Inquiry.objects.filter(property__agent=user).select_related("property", "customer").order_by("-created_at")

        if status_filter and status_filter != "all":
            inquiries = inquiries.filter(status=status_filter)

        if search_query:
            inquiries = inquiries.filter(
                Q(name__icontains=search_query)
                | Q(email__icontains=search_query)
                | Q(property__title__icontains=search_query)
                | Q(property__property_code__icontains=search_query)
                | Q(message__icontains=search_query)
            )

        all_inqs = Inquiry.objects.filter(property__agent=user)

        context = {
            "page_title": "Property Inquiries",
            "page_description": "Inquiries received from interested buyers and tenants",
            "inquiries": inquiries,
            "selected_status": status_filter,
            "search_query": search_query,
            "total_count": all_inqs.count(),
            "pending_count": all_inqs.filter(status="pending").count(),
            "replied_count": all_inqs.filter(status="replied").count(),
            "closed_count": all_inqs.filter(status="closed").count(),
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/inquiries.html", context)


class AgentUpdateInquiryStatusView(AgentBaseView):

    def _update(self, request, pk, status):
        user = request.user
        inquiry = get_object_or_404(Inquiry, pk=pk, property__agent=user)
        if status in ["pending", "replied", "closed"]:
            inquiry.status = status
            inquiry.save()
            messages.success(request, f"Inquiry marked as {status.capitalize()}.")
        return redirect(request.META.get("HTTP_REFERER", "agent_inquiries"))

    def get(self, request, pk, status):
        return self._update(request, pk, status)

    def post(self, request, pk, status):
        return self._update(request, pk, status)


class AgentReplyInquiryView(AgentBaseView):

    def get(self, request, pk):
        return redirect(request.META.get("HTTP_REFERER", "agent_inquiries"))

    def post(self, request, pk):
        user = request.user
        inquiry = get_object_or_404(Inquiry, pk=pk, property__agent=user)
        reply_text = request.POST.get("reply_message", "").strip()
        if reply_text:
            inquiry.reply_message = reply_text
            inquiry.replied_by = user
            inquiry.replied_at = timezone.now()
            inquiry.status = "replied"
            inquiry.save()

            if inquiry.customer:
                Notification.objects.create(
                    user=inquiry.customer,
                    title=f"Reply on {inquiry.property.title}",
                    message=f"Agent {user.get_full_name() or user.username} replied: {reply_text[:120]}",
                    notification_type="inquiry",
                )
            messages.success(request, f"Reply sent successfully to {inquiry.name}.")
        else:
            messages.error(request, "Reply message cannot be empty.")
        return redirect(request.META.get("HTTP_REFERER", "agent_inquiries"))


class AgentNotificationView(AgentBaseView):

    def get(self, request):
        user = request.user
        notifications = Notification.objects.filter(user=user).order_by("-created_at")
        total_notifications = notifications.count()
        unread_count = notifications.filter(is_read=False).count()
        read_count = notifications.filter(is_read=True).count()

        context = {
            "page_title": "Notifications",
            "page_description": "Alerts and updates relevant to your properties and inquiries",
            "notifications": notifications,
            "total_notifications": total_notifications,
            "unread_count": unread_count,
            "read_count": read_count,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/notifications.html", context)


class AgentMarkAllReadView(AgentBaseView):

    def _mark_all_read(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("agent_notification")

    def get(self, request):
        return self._mark_all_read(request)

    def post(self, request):
        return self._mark_all_read(request)


class AgentDeleteNotificationView(AgentBaseView):

    def _delete(self, request, pk):
        notification = get_object_or_404(Notification, pk=pk, user=request.user)
        notification.delete()
        messages.success(request, "Notification deleted.")
        return redirect("agent_notification")

    def get(self, request, pk):
        return self._delete(request, pk)

    def post(self, request, pk):
        return self._delete(request, pk)


class AgentProfileView(AgentBaseView):

    def get(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)

        own_props = Property.objects.filter(agent=user)
        total_props = own_props.count()
        available_props = own_props.filter(status="available").count()
        total_inquiries = Inquiry.objects.filter(property__agent=user).count()

        context = {
            "page_title": "Agent Profile",
            "page_description": "Manage your agent profile and contact details",
            "profile": profile,
            "total_properties": total_props,
            "available_properties": available_props,
            "total_inquiries": total_inquiries,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/profile.html", context)

    def post(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)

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
        return redirect("agent_profile")


class AgentSettingsView(AgentBaseView):

    def get(self, request):
        context = {
            "page_title": "Agent Settings",
            "page_description": "Manage security and credentials",
            "error": None,
        }
        context.update(self.get_badge_counts(request.user))
        return render(request, "agent_pannel/settings.html", context)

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
                return redirect("agent_settings")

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
                return redirect("agent_settings")

        context = {
            "page_title": "Agent Settings",
            "page_description": "Manage security and credentials",
            "error": error,
        }
        context.update(self.get_badge_counts(user))
        return render(request, "agent_pannel/settings.html", context)
