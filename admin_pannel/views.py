from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponseBadRequest
from django.utils.decorators import method_decorator
from django.views import View
from django.contrib import messages
from django.contrib.auth.models import User
from datetime import date
from django.contrib.auth import update_session_auth_hash
from django.db.models import Count, Sum, Q
from django.db.models.functions import TruncMonth
from django.utils import timezone
from django.utils.dateparse import parse_date
from account.decorators import admin_required
from account.models import UserProfile
from agent_pannel.models import Property
from customer_pannel.models import Inquiry
from admin_pannel.models import Notification


def get_admin_badge_counts(user=None):
    if user:
        unread_notifications_count = Notification.objects.filter(Q(user=user) | Q(user__isnull=True), is_read=False).count()
    else:
        unread_notifications_count = Notification.objects.filter(user__isnull=True, is_read=False).count()
    pending_inquiries_count = Inquiry.objects.filter(status="pending").count()
    return {
        "unread_notifications_count": unread_notifications_count,
        "pending_inquiries_count": pending_inquiries_count,
    }


@method_decorator(admin_required, name="dispatch")
class AdminBaseView(View):
    """Common base for every admin-panel view: enforces the
    admin_required decorator and offers a helper for badge counts."""

    def get_badge_counts(self, user=None):
        return get_admin_badge_counts(user)


class AdminDashboardView(AdminBaseView):

    def get(self, request):
        chart_names = ("monthly", "status", "purpose", "property_type", "status_count", "inquiries")
        chart_dates = {}
        for chart_name in chart_names:
            start_value = request.GET.get(f"{chart_name}_from", "")
            end_value = request.GET.get(f"{chart_name}_to", "")
            start_date = parse_date(start_value) if start_value else None
            end_date = parse_date(end_value) if end_value else None
            if (start_value and start_date is None) or (end_value and end_date is None):
                return HttpResponseBadRequest("Enter valid dates for the chart filter.")
            if start_date and end_date and start_date > end_date:
                return HttpResponseBadRequest("The start date must be on or before the end date.")
            chart_dates[chart_name] = {
                "from": start_value,
                "to": end_value,
                "start_date": start_date,
                "end_date": end_date,
            }

        def apply_chart_dates(queryset, chart_name):
            date_range = chart_dates[chart_name]
            if date_range["start_date"]:
                queryset = queryset.filter(created_at__date__gte=date_range["start_date"])
            if date_range["end_date"]:
                queryset = queryset.filter(created_at__date__lte=date_range["end_date"])
            return queryset

        total_properties = Property.objects.count()
        available_properties = Property.objects.filter(status="available").count()
        pending_properties = Property.objects.filter(status="pending").count()
        sold_properties = Property.objects.filter(status="sold").count()
        rented_properties = Property.objects.filter(status="rented").count()
        total_customers = User.objects.filter(profile__account_type="customer").count()
        total_agents = User.objects.filter(profile__account_type="agent").count()

        revenue_agg = Property.objects.filter(status="sold").aggregate(total=Sum("price"))
        total_revenue = revenue_agg["total"] or 0

        status_colors = {
            "available": "#22c55e",
            "pending": "#f59e0b",
            "sold": "#3b82f6",
            "rented": "#8b5cf6",
        }
        status_labels = {
            "available": "Available",
            "pending": "Pending",
            "sold": "Sold",
            "rented": "Rented",
        }
        status_counts = dict(
            apply_chart_dates(Property.objects.all(), "status")
            .values("status")
            .annotate(total=Count("id"))
            .values_list("status", "total")
        )
        status_chart_total = sum(status_counts.values())
        status_chart = [
            {
                "label": status_labels[status],
                "value": status_counts.get(status, 0),
                "color": color,
                "percent": round(status_counts.get(status, 0) / max(status_chart_total, 1) * 100),
            }
            for status, color in status_colors.items()
        ]

        purpose_colors = {"Sale": "#2563eb", "Rent": "#14b8a6"}
        purpose_counts = dict(
            apply_chart_dates(Property.objects.all(), "purpose")
            .values("purpose")
            .annotate(total=Count("id"))
            .values_list("purpose", "total")
        )
        purpose_chart_total = sum(purpose_counts.values())
        purpose_chart = [
            {
                "label": "For Sale" if purpose == "Sale" else "For Rent",
                "value": purpose_counts.get(purpose, 0),
                "color": color,
                "percent": round(purpose_counts.get(purpose, 0) / max(purpose_chart_total, 1) * 100),
            }
            for purpose, color in purpose_colors.items()
        ]

        def conic_gradient(items, total, fallback="#e5e7eb"):
            if not total:
                return f"conic-gradient({fallback} 0% 100%)"
            stops = []
            position = 0
            for item in items:
                next_position = position + item["value"] / total * 100
                stops.append(f'{item["color"]} {position:.2f}% {next_position:.2f}%')
                position = next_position
            return f'conic-gradient({", ".join(stops)})'

        status_chart_style = conic_gradient(status_chart, status_chart_total)
        purpose_chart_style = conic_gradient(purpose_chart, purpose_chart_total)

        monthly_rows = list(
            apply_chart_dates(Property.objects.all(), "monthly")
            .annotate(month=TruncMonth("created_at"))
            .values("month", "purpose")
            .annotate(total=Count("id"))
            .order_by("month")
        )
        monthly_totals = {}
        for row in monthly_rows:
            month = row["month"]
            if month not in monthly_totals:
                monthly_totals[month] = {"Sale": 0, "Rent": 0}
            monthly_totals[month][row["purpose"]] = row["total"]

        monthly_properties = []
        for month, totals in monthly_totals.items():
            highest_value = max(totals["Sale"], totals["Rent"], 1)
            monthly_properties.append({
                "label": month.strftime("%b %y"),
                "sale_count": totals["Sale"],
                "rent_count": totals["Rent"],
                "sale_percent": round(totals["Sale"] / highest_value * 100),
                "rent_percent": round(totals["Rent"] / highest_value * 100),
            })

        property_type_colors = ("#2563eb", "#14b8a6", "#f59e0b", "#8b5cf6", "#ef4444")
        property_type_rows = list(
            apply_chart_dates(Property.objects.all(), "property_type")
            .values("property_type")
            .annotate(total=Count("id"))
            .order_by("property_type")
        )
        property_type_chart = [
            {
                "label": row["property_type"],
                "value": row["total"],
                "color": property_type_colors[index % len(property_type_colors)],
                "percent": round(
                    row["total"] / max(sum(item["total"] for item in property_type_rows), 1) * 100
                ),
            }
            for index, row in enumerate(property_type_rows)
        ]
        property_type_total = sum(item["value"] for item in property_type_chart)
        property_type_chart_style = conic_gradient(property_type_chart, property_type_total)

        status_count_counts = dict(
            apply_chart_dates(Property.objects.all(), "status_count")
            .values("status")
            .annotate(total=Count("id"))
            .values_list("status", "total")
        )
        status_count_total = sum(status_count_counts.values())
        status_count_chart = [
            {
                "label": status_labels[status],
                "value": status_count_counts.get(status, 0),
                "color": color,
                "percent": round(
                    status_count_counts.get(status, 0) / max(status_count_total, 1) * 100
                ),
            }
            for status, color in status_colors.items()
        ]

        inquiry_rows = list(
            apply_chart_dates(Inquiry.objects.all(), "inquiries")
            .annotate(month=TruncMonth("created_at"))
            .values("month")
            .annotate(total=Count("id"))
            .order_by("month")
        )[-12:]
        inquiry_chart = [
            {"label": row["month"].strftime("%b %Y"), "value": row["total"]}
            for row in inquiry_rows
        ]
        if inquiry_chart:
            max_inquiries = max(item["value"] for item in inquiry_chart) or 1
            last_index = max(len(inquiry_chart) - 1, 1)
            for index, item in enumerate(inquiry_chart):
                item["x"] = round(30 + index * 540 / last_index, 1)
                item["y"] = round(170 - item["value"] / max_inquiries * 140, 1)
            inquiry_chart_points = " ".join(
                f'{item["x"]},{item["y"]}' for item in inquiry_chart
            )
        else:
            inquiry_chart_points = ""

        recent_properties = Property.objects.select_related("agent").order_by("-created_at")[:6]
        recent_inquiries = Inquiry.objects.select_related("property").order_by("-created_at")[:5]

        context = {
            "page_title": "Dashboard",
            "page_description": "Welcome back, Admin",
            "total_properties": total_properties,
            "available_properties": available_properties,
            "pending_properties": pending_properties,
            "sold_properties": sold_properties,
            "rented_properties": rented_properties,
            "total_customers": total_customers,
            "total_agents": total_agents,
            "total_revenue": total_revenue,
            "status_chart": status_chart,
            "purpose_chart": purpose_chart,
            "purpose_chart_total": purpose_chart_total,
            "status_chart_style": status_chart_style,
            "purpose_chart_style": purpose_chart_style,
            "property_type_chart": property_type_chart,
            "property_type_chart_style": property_type_chart_style,
            "property_type_total": property_type_total,
            "status_chart_total": status_chart_total,
            "status_count_chart": status_count_chart,
            "monthly_properties": monthly_properties,
            "inquiry_chart": inquiry_chart,
            "inquiry_chart_points": inquiry_chart_points,
            "chart_dates": chart_dates,
            "recent_properties": recent_properties,
            "recent_inquiries": recent_inquiries,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/dashboard.html", context)


class AdminSalesRentalsView(AdminBaseView):

    def get(self, request):
        sold_properties = Property.objects.filter(status="sold").select_related("agent").order_by("-updated_at")
        rented_properties = Property.objects.filter(status="rented").select_related("agent").order_by("-updated_at")

        monthly_rows = Property.objects.filter(status__in=["sold", "rented"]).annotate(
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
            "page_title": "Sales and Rentals",
            "page_description": "Track properties currently sold or rented",
            "sold_properties": sold_properties,
            "rented_properties": rented_properties,
            "sold_count": sold_properties.count(),
            "rented_count": rented_properties.count(),
            "monthly_activity": monthly_activity,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/sales_rentals.html", context)


class AdminPropertiesView(AdminBaseView):

    def get(self, request):
        status_filter = request.GET.get("status", "all")
        search_query = request.GET.get("q", "").strip()
        property_type = request.GET.get("type", "all")
        purpose_filter = request.GET.get("purpose", "all")

        properties = Property.objects.select_related("agent").order_by("-created_at")

        if status_filter and status_filter != "all":
            properties = properties.filter(status=status_filter)

        if property_type and property_type != "all":
            properties = properties.filter(property_type=property_type)

        if purpose_filter and purpose_filter != "all":
            properties = properties.filter(purpose=purpose_filter)

        if search_query:
            properties = properties.filter(
                Q(title__icontains=search_query)
                | Q(location__icontains=search_query)
                | Q(property_code__icontains=search_query)
                | Q(agent__username__icontains=search_query)
            )

        context = {
            "page_title": "Properties Management",
            "page_description": "Review, approve, and oversee all real estate listings",
            "properties": properties,
            "selected_status": status_filter,
            "search_query": search_query,
            "selected_type": property_type,
            "selected_purpose": purpose_filter,
            "property_type_options": [
                (type_value, type_label, type_value == property_type)
                for type_value, type_label in Property.PROPERTY_TYPES
            ],
            "purpose_options": [
                (purpose_value, purpose_label, purpose_value == purpose_filter)
                for purpose_value, purpose_label in Property.PURPOSE_CHOICES
            ],
            "property_types": Property.PROPERTY_TYPES,
            "total_count": Property.objects.count(),
            "available_count": Property.objects.filter(status="available").count(),
            "pending_count": Property.objects.filter(status="pending").count(),
            "sold_count": Property.objects.filter(status="sold").count(),
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/properties.html", context)


class AdminPropertyDetailView(AdminBaseView):

    def get(self, request, pk):
        property_obj = get_object_or_404(Property.objects.select_related("agent"), pk=pk)
        gallery_images = property_obj.gallery_images.all()
        inquiries = property_obj.inquiries.all().order_by("-created_at")

        context = {
            "page_title": property_obj.title,
            "page_description": f"Details for {property_obj.property_code}",
            "property": property_obj,
            "gallery_images": gallery_images,
            "inquiries": inquiries,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/property_detail.html", context)


class AdminApprovePropertyView(AdminBaseView):

    def _approve(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        property_obj.status = "available"
        property_obj.save()

        Notification.objects.create(
            user=property_obj.agent,
            title="Property Approved",
            message=f"Your property '{property_obj.title}' ({property_obj.property_code}) has been approved and is now live.",
            notification_type="property",
        )
        messages.success(request, f"Property '{property_obj.title}' has been approved.")
        return redirect(request.META.get("HTTP_REFERER", "admin_properties"))

    def get(self, request, pk):
        return self._approve(request, pk)

    def post(self, request, pk):
        return self._approve(request, pk)


class AdminRejectPropertyView(AdminBaseView):

    def _reject(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        property_obj.status = "rejected"
        property_obj.save()

        Notification.objects.create(
            user=property_obj.agent,
            title="Property Rejected",
            message=f"Your property '{property_obj.title}' ({property_obj.property_code}) was reviewed and rejected.",
            notification_type="property",
        )
        messages.warning(request, f"Property '{property_obj.title}' has been rejected.")
        return redirect(request.META.get("HTTP_REFERER", "admin_properties"))

    def get(self, request, pk):
        return self._reject(request, pk)

    def post(self, request, pk):
        return self._reject(request, pk)


class AdminApproveFeatureRequestView(AdminBaseView):

    def _approve_feature(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        property_obj.is_featured = True
        property_obj.featured_request_status = "approved"
        property_obj.save(update_fields=["is_featured", "featured_request_status", "updated_at"])
        messages.success(request, f"'{property_obj.title}' is now featured.")
        return redirect(request.META.get("HTTP_REFERER", "admin_properties"))

    def get(self, request, pk):
        return self._approve_feature(request, pk)

    def post(self, request, pk):
        return self._approve_feature(request, pk)


class AdminRejectFeatureRequestView(AdminBaseView):

    def _reject_feature(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        property_obj.is_featured = False
        property_obj.featured_request_status = "rejected"
        property_obj.save(update_fields=["is_featured", "featured_request_status", "updated_at"])
        messages.warning(request, f"Featured request for '{property_obj.title}' was rejected.")
        return redirect(request.META.get("HTTP_REFERER", "admin_properties"))

    def get(self, request, pk):
        return self._reject_feature(request, pk)

    def post(self, request, pk):
        return self._reject_feature(request, pk)


class AdminRemoveFeaturedView(AdminBaseView):

    def _remove_featured(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        property_obj.is_featured = False
        property_obj.featured_request_status = "none"
        property_obj.save(update_fields=["is_featured", "featured_request_status", "updated_at"])
        messages.success(request, f"'{property_obj.title}' is no longer featured.")
        return redirect(request.META.get("HTTP_REFERER", "admin_properties"))

    def get(self, request, pk):
        return self._remove_featured(request, pk)

    def post(self, request, pk):
        return self._remove_featured(request, pk)


class AdminDeletePropertyView(AdminBaseView):

    def _delete(self, request, pk):
        property_obj = get_object_or_404(Property, pk=pk)
        title = property_obj.title
        property_obj.delete()
        messages.success(request, f"Property '{title}' was deleted successfully.")
        return redirect("admin_properties")

    def get(self, request, pk):
        return self._delete(request, pk)

    def post(self, request, pk):
        return self._delete(request, pk)


class AdminAgentsView(AdminBaseView):

    def get(self, request):
        search_query = request.GET.get("q", "").strip()
        agents = User.objects.filter(profile__account_type="agent").annotate(
            prop_count=Count("properties")
        ).order_by("-date_joined")

        if search_query:
            agents = agents.filter(
                Q(username__icontains=search_query)
                | Q(email__icontains=search_query)
                | Q(first_name__icontains=search_query)
                | Q(last_name__icontains=search_query)
                | Q(profile__phone_number__icontains=search_query)
            )

        context = {
            "page_title": "Agents Management",
            "page_description": "Manage verified real estate agents and their active listings",
            "agents": agents,
            "search_query": search_query,
            "total_agents": agents.count(),
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/agents.html", context)


class AdminAddAgentView(AdminBaseView):

    def get(self, request):
        context = {
            "page_title": "Add New Agent",
            "page_description": "Register a new real estate agent in the platform",
            "error": None,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/add_agent.html", context)

    def post(self, request):
        error = None
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        password = request.POST.get("password", "").strip()
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        phone = request.POST.get("phone", "").strip()

        if not username or not email or not password:
            error = "Username, email, and password are required."
        elif User.objects.filter(username=username).exists():
            error = "Username is already taken."
        elif User.objects.filter(email=email).exists():
            error = "Email address is already in use."
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            profile, _ = UserProfile.objects.get_or_create(user=user)
            profile.account_type = "agent"
            profile.phone_number = phone
            profile.save()

            messages.success(request, f"Agent '{username}' created successfully.")
            return redirect("admin_agents")

        context = {
            "page_title": "Add New Agent",
            "page_description": "Register a new real estate agent in the platform",
            "error": error,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/add_agent.html", context)


class AdminCustomersView(AdminBaseView):

    def get(self, request):
        search_query = request.GET.get("q", "").strip()
        customers = User.objects.filter(profile__account_type="customer").annotate(
            inquiry_count=Count("customer_inquiries"),
            favorite_count=Count("favorites")
        ).order_by("-date_joined")

        if search_query:
            customers = customers.filter(
                Q(username__icontains=search_query)
                | Q(email__icontains=search_query)
                | Q(first_name__icontains=search_query)
                | Q(last_name__icontains=search_query)
                | Q(profile__phone_number__icontains=search_query)
            )

        context = {
            "page_title": "Customers Management",
            "page_description": "View and manage registered property buyers and renters",
            "customers": customers,
            "search_query": search_query,
            "total_customers": customers.count(),
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/customers.html", context)


class AdminToggleUserStatusView(AdminBaseView):

    def _toggle(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        if user.is_superuser:
            messages.error(request, "Cannot deactivate superuser.")
        else:
            user.is_active = not user.is_active
            user.save()
            status_text = "activated" if user.is_active else "deactivated"
            messages.success(request, f"User '{user.username}' has been {status_text}.")
        return redirect(request.META.get("HTTP_REFERER", "admin_dashboard"))

    def get(self, request, user_id):
        return self._toggle(request, user_id)

    def post(self, request, user_id):
        return self._toggle(request, user_id)


class AdminDeleteUserView(AdminBaseView):

    def get(self, request, user_id):
        return redirect(request.META.get("HTTP_REFERER", "admin_dashboard"))

    def post(self, request, user_id):
        user = get_object_or_404(User.objects.select_related("profile"), id=user_id)
        if user.is_staff or user.is_superuser:
            messages.error(request, "Staff and superuser accounts cannot be deleted here.")
        elif not hasattr(user, "profile") or user.profile.account_type not in ["agent", "customer"]:
            messages.error(request, "Only agent and customer accounts can be deleted.")
        else:
            username = user.username
            account_type = user.profile.account_type
            user.delete()
            messages.success(request, f"{account_type.capitalize()} account '{username}' was deleted.")

        return redirect(request.META.get("HTTP_REFERER", "admin_dashboard"))


class AdminInquiriesView(AdminBaseView):

    def get(self, request):
        status_filter = request.GET.get("status", "all")
        search_query = request.GET.get("q", "").strip()

        inquiries = Inquiry.objects.select_related("property", "customer").order_by("-created_at")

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

        context = {
            "page_title": "Inquiries Management",
            "page_description": "Monitor and manage inquiries submitted across all properties",
            "inquiries": inquiries,
            "selected_status": status_filter,
            "search_query": search_query,
            "total_count": Inquiry.objects.count(),
            "pending_count": Inquiry.objects.filter(status="pending").count(),
            "replied_count": Inquiry.objects.filter(status="replied").count(),
            "closed_count": Inquiry.objects.filter(status="closed").count(),
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/inquiries.html", context)


class AdminUpdateInquiryStatusView(AdminBaseView):

    def _update(self, request, pk, status):
        inquiry = get_object_or_404(Inquiry, pk=pk)
        if status in ["pending", "replied", "closed"]:
            inquiry.status = status
            inquiry.save()
            messages.success(request, f"Inquiry status updated to {status.capitalize()}.")
        return redirect(request.META.get("HTTP_REFERER", "admin_inquiries"))

    def get(self, request, pk, status):
        return self._update(request, pk, status)

    def post(self, request, pk, status):
        return self._update(request, pk, status)


class AdminDeleteInquiryView(AdminBaseView):

    def _delete(self, request, pk):
        inquiry = get_object_or_404(Inquiry, pk=pk)
        inquiry.delete()
        messages.success(request, "Inquiry deleted successfully.")
        return redirect(request.META.get("HTTP_REFERER", "admin_inquiries"))

    def get(self, request, pk):
        return self._delete(request, pk)

    def post(self, request, pk):
        return self._delete(request, pk)


class AdminDeleteInquiriesByDateView(AdminBaseView):

    def get(self, request):
        return redirect("admin_inquiries")

    def post(self, request):
        start_date_value = request.POST.get("start_date", "").strip()
        end_date_value = request.POST.get("end_date", "").strip()
        try:
            start_date = date.fromisoformat(start_date_value)
            end_date = date.fromisoformat(end_date_value)
        except ValueError:
            messages.error(request, "Please choose valid inquiry start and end dates.")
            return redirect("admin_inquiries")

        if start_date > end_date:
            messages.error(request, "The inquiry start date cannot be later than the end date.")
            return redirect("admin_inquiries")

        deleted_count, _ = Inquiry.objects.filter(
            created_at__date__range=(start_date, end_date),
        ).delete()
        messages.success(request, f"Deleted {deleted_count} inquiry(s) from {start_date:%B %d, %Y} to {end_date:%B %d, %Y}.")
        return redirect("admin_inquiries")


class AdminReplyInquiryView(AdminBaseView):

    def get(self, request, pk):
        return redirect(request.META.get("HTTP_REFERER", "admin_inquiries"))

    def post(self, request, pk):
        inquiry = get_object_or_404(Inquiry, pk=pk)
        reply_text = request.POST.get("reply_message", "").strip()
        if reply_text:
            inquiry.reply_message = reply_text
            inquiry.replied_by = request.user
            inquiry.replied_at = timezone.now()
            inquiry.status = "replied"
            inquiry.save()

            # Notify customer if registered
            if inquiry.customer:
                Notification.objects.create(
                    user=inquiry.customer,
                    title=f"Reply on {inquiry.property.title}",
                    message=f"Administrator replied: {reply_text[:120]}",
                    notification_type="inquiry",
                )
            messages.success(request, f"Reply sent successfully to {inquiry.name}.")
        else:
            messages.error(request, "Reply message cannot be empty.")
        return redirect(request.META.get("HTTP_REFERER", "admin_inquiries"))


class AdminNotificationView(AdminBaseView):

    def get(self, request):
        notifications = Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True)).order_by("-created_at")
        unread_count = notifications.filter(is_read=False).count()
        total_notifications = notifications.count()

        context = {
            "page_title": "Notifications",
            "page_description": "Stay updated with recent activities across NivasMitra",
            "notifications": notifications,
            "unread_count": unread_count,
            "total_notifications": total_notifications,
            "read_count": total_notifications - unread_count,
        }
        context.update(self.get_badge_counts(request.user))
        return render(request, "admin_pannel/notifications.html", context)


class AdminMarkAllReadView(AdminBaseView):

    def _mark_all_read(self, request):
        Notification.objects.filter(Q(user=request.user) | Q(user__isnull=True), is_read=False).update(is_read=True)
        messages.success(request, "All notifications marked as read.")
        return redirect("admin_notification")

    def get(self, request):
        return self._mark_all_read(request)

    def post(self, request):
        return self._mark_all_read(request)


class AdminDeleteNotificationView(AdminBaseView):

    def _delete(self, request, pk):
        notification = get_object_or_404(Notification, Q(user=request.user) | Q(user__isnull=True), pk=pk)
        notification.delete()
        messages.success(request, "Notification deleted.")
        return redirect("admin_notification")

    def get(self, request, pk):
        return self._delete(request, pk)

    def post(self, request, pk):
        return self._delete(request, pk)


class AdminDeleteNotificationsByDateView(AdminBaseView):

    def get(self, request):
        return redirect("admin_notification")

    def post(self, request):
        start_date_value = request.POST.get("start_date", "").strip()
        end_date_value = request.POST.get("end_date", "").strip()
        try:
            start_date = date.fromisoformat(start_date_value)
            end_date = date.fromisoformat(end_date_value)
        except ValueError:
            messages.error(request, "Please choose valid start and end dates.")
            return redirect("admin_notification")

        if start_date > end_date:
            messages.error(request, "The start date cannot be later than the end date.")
            return redirect("admin_notification")

        deleted_count, _ = Notification.objects.filter(
            Q(user=request.user) | Q(user__isnull=True),
            created_at__date__range=(start_date, end_date),
        ).delete()
        messages.success(request, f"Deleted {deleted_count} notification(s) from {start_date:%B %d, %Y} to {end_date:%B %d, %Y}.")
        return redirect("admin_notification")


class AdminProfileView(AdminBaseView):

    def get(self, request):
        user = request.user
        profile, _ = UserProfile.objects.get_or_create(user=user)

        total_props = Property.objects.count()
        total_users = User.objects.count()
        total_inquiries = Inquiry.objects.count()

        context = {
            "page_title": "My Profile",
            "page_description": "Manage your administrator account details",
            "profile": profile,
            "total_properties": total_props,
            "total_users": total_users,
            "total_inquiries": total_inquiries,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/profile.html", context)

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
        return redirect("admin_profile")


class AdminSettingsView(AdminBaseView):

    def get(self, request):
        context = {
            "page_title": "Settings",
            "page_description": "Manage your account and security settings",
            "error": None,
            "success": None,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/settings.html", context)

    def post(self, request):
        user = request.user
        error = None
        success = None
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
                return redirect("admin_settings")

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
                return redirect("admin_settings")

        context = {
            "page_title": "Settings",
            "page_description": "Manage your account and security settings",
            "error": error,
            "success": success,
        }
        context.update(self.get_badge_counts())
        return render(request, "admin_pannel/settings.html", context)
