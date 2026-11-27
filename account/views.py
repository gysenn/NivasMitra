from django.conf import settings
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login as auth_login, logout as auth_logout
from django.contrib.auth import views as auth_views
from .models import UserProfile
from .decorators import role_redirect
from agent_pannel.models import Property
from customer_pannel.models import Inquiry
from admin_pannel.models import Notification
from django.db.models import Count, F, Q
from django.core.paginator import Paginator
from django.core.mail import send_mail
from django.shortcuts import redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from algorithms import filter_properties, generate_otp, merge_sort, rank_properties


class IndexView(View):

    def get(self, request):
        area = request.GET.get("area", "").strip()
        property_type = request.GET.get("property_type", "").strip()
        average_price = request.GET.get("max_price", request.GET.get("average_price", "")).strip()
        category = request.GET.get("category", "").strip()

        available_properties = Property.objects.filter(status="available").select_related("agent").prefetch_related("gallery_images")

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

        ranked_properties = available_properties.annotate(
            inquiry_count=Count("inquiries", distinct=True),
            favorite_count=Count("favorited_by", distinct=True),
        )
        top_listings = rank_properties(ranked_properties)[:10]
        featured_listings = available_properties.filter(is_featured=True).order_by("-created_at")[:8]

        total_properties_count = Property.objects.filter(status="available").count()

        return render(
            request,
            "index.html",
            {
                "top_listings": top_listings,
                "featured_listings": featured_listings,
                "selected_category": category,
                "property_type_options": [
                    (value, label, value == property_type)
                    for value, label in Property.PROPERTY_TYPES
                ],
                "total_properties_count": total_properties_count,
            }
        )

    def post(self, request):
        first_name = request.POST.get("first_name", "").strip()
        last_name = request.POST.get("last_name", "").strip()
        email = request.POST.get("user_gmail", "").strip()
        phone = request.POST.get("user_phone", "").strip()
        message = request.POST.get("user_message", "").strip()

        if email and message:
            full_name = f"{first_name} {last_name}".strip() or email
            Notification.objects.create(
                title=f"Contact Message from {full_name}",
                message=f"Email: {email}, Phone: {phone}\nMessage: {message}",
                notification_type="inquiry"
            )
        return redirect("index")


class PublicPropertyListView(View):

    def get(self, request, listing_type="all"):
        area = request.GET.get("area", "").strip()
        property_type = request.GET.get("property_type", "").strip()
        max_price = request.GET.get("max_price", "").strip()
        properties = Property.objects.filter(status="available").select_related("agent").prefetch_related("gallery_images")

        if listing_type == "top":
            properties = properties.annotate(
                inquiry_count=Count("inquiries", distinct=True),
                favorite_count=Count("favorited_by", distinct=True),
            )
        elif listing_type == "featured":
            properties = properties.filter(is_featured=True).order_by("-created_at")
        elif listing_type in {"buy", "rent"}:
            properties = properties.filter(purpose__iexact="Sale" if listing_type == "buy" else "Rent")
        properties = filter_properties(properties, location=area, property_type=property_type)
        if max_price:
            try:
                properties = filter_properties(
                    properties,
                    max_price=float(max_price.replace(",", "").replace("Rs.", "").strip()),
                )
            except ValueError:
                pass

        sort_by = request.GET.get("sort", "newest")
        if listing_type == "top":
            ordered_properties = rank_properties(properties)
        elif sort_by == "price_asc":
            ordered_properties = merge_sort(properties, key=lambda item: item.price)
        elif sort_by == "price_desc":
            ordered_properties = merge_sort(properties, key=lambda item: item.price, reverse=True)
        elif sort_by == "area_asc":
            ordered_properties = merge_sort(properties, key=lambda item: item.area)
        else:
            ordered_properties = merge_sort(properties, key=lambda item: item.created_at, reverse=True)
        paginator = Paginator(ordered_properties, 6)
        page_obj = paginator.get_page(request.GET.get("page", 1))

        return render(request, "public_properties.html", {
            "properties": page_obj,
            "page_obj": page_obj,
            "listing_type": listing_type,
            "area": area,
            "property_type": property_type,
            "sort_by": sort_by,
            "sort_is_newest": sort_by == "newest",
            "sort_is_price_asc": sort_by == "price_asc",
            "sort_is_price_desc": sort_by == "price_desc",
            "sort_is_area_asc": sort_by == "area_asc",
            "property_type_options": [
                (value, label, value == property_type)
                for value, label in Property.PROPERTY_TYPES
            ],
            "max_price": max_price,
        })


class ServiceView(View):

    def get(self, request):
        return render(request, "service.html", {"service_type": request.GET.get("type", "buy")})


class AboutView(View):

    def get(self, request):
        return render(request, "about.html")


class LoginView(View):

    def get(self, request):
        if request.user.is_authenticated:
            return role_redirect(request.user)
        return render(
            request,
            "login.html"
        )

    def post(self, request):
        identifier = request.POST.get("user_gmail", "").strip()
        upassword = request.POST.get("user_password", "")

        try:
            user = User.objects.get(email=identifier)
        except User.DoesNotExist:
            return render(
            request,
            "login.html",
            {"email_error": "Email doesn't match."}
            )

        if not user.check_password(upassword):
            return render(
                request,
                "login.html",
                {"password_error": "Password doesn't match."}
                )

        if not user.is_active:
            return render(
                request,
                "login.html",
                {"error": "Your account has been deactivated. Please contact administrator."}
                )

        auth_login(request, user)
        return role_redirect(user, request)


class LogoutView(View):

    def get(self, request):
        auth_logout(request)
        return redirect("login")

    def post(self, request):
        auth_logout(request)
        return redirect("login")


class PropertyDetailView(View):

    def get(self, request, pk):
        try:
            property_obj = Property.objects.prefetch_related("gallery_images").get(pk=pk)
        except Property.DoesNotExist:
            return redirect("index")

        Property.objects.filter(pk=property_obj.pk).update(view_count=F("view_count") + 1)
        property_obj.view_count += 1

        is_favorited = False
        if request.user.is_authenticated:
            from customer_pannel.models import Favorite
            is_favorited = Favorite.objects.filter(customer=request.user, property=property_obj).exists()

        return render(
            request,
            "property_detail.html",
            {
                "property": property_obj,
                "is_favorited": is_favorited,
            }
        )

    def post(self, request, pk):
        if not request.user.is_authenticated:
            return redirect(f"{reverse('login')}?next={request.path}")

        try:
            property_obj = Property.objects.prefetch_related("gallery_images").get(pk=pk)
        except Property.DoesNotExist:
            return redirect("index")

        name = request.POST.get("name", "").strip()
        email = request.POST.get("email", "").strip()
        phone = request.POST.get("phone", "").strip()
        message = request.POST.get("message", "").strip()

        if not name or not email or not message:
            return render(
                request,
                "property_detail.html",
                {
                    "property": property_obj,
                    "error": "Please fill in all required fields (Name, Email, Message)."
                }
            )

        customer = request.user if request.user.is_authenticated else None
        Inquiry.objects.create(
            property=property_obj,
            customer=customer,
            name=name,
            email=email,
            phone=phone,
            message=message
        )

        Notification.objects.create(
            title=f"New Inquiry for {property_obj.title}",
            message=f"{name} ({email}, {phone}) inquired: {message}",
            notification_type="inquiry"
        )

        return render(
            request,
            "property_detail.html",
            {
                "property": property_obj,
                "success": "Your inquiry has been submitted successfully! The agent will contact you soon."
            }
        )


class SignupView(View):

    def get(self, request):
        return render(
            request,
            "signup.html"
        )

    def post(self, request):
        username = request.POST.get("user_name", "").strip()
        email = request.POST.get("user_gmail", "").strip()
        account_type = request.POST.get("account_type", "").strip()
        password = request.POST.get("user_password", "")
        confirm_password = request.POST.get("user_cofrimpassword", "")

        if User.objects.filter(username=username, email=email).exists():
            return render(
                request,
                "signup.html",
                {
                    "username_error": "Username already exists.",
                    "email_error": "Email already exists."
                }
            )
        if User.objects.filter(username=username).exists():
            return render(
                request,
                "signup.html",
                {"username_error": "Username already exists."}
            )
        if User.objects.filter(email=email).exists():
            return render(
                request,
                "signup.html",
                {"email_error": "Email already exists."}
            )

        if account_type not in ["customer", "agent"]:
            return render(
                request,
                "signup.html",
                {"account_type_error": "Please select a valid account type."}
            )

        if password != confirm_password:
            return render(
                request,
                "signup.html",
                {"confirm_password_error": "Passwords do not match."}
            )

        otp = generate_otp()

        request.session["signup_data"] = {
            "username": username,
            "email": email,
            "account_type": account_type,
            "password": password,
        }

        request.session["signup_otp"] = otp
        request.session["otp_verification"] = True

        try:
            send_mail(
                "NivasMitra Signup Verification",
                f"Your NivasMitra verification OTP is: {otp}",
                None,
                [email],
                fail_silently=False,
            )
        except Exception:
            pass

        return redirect("otp_conformation_page")

class OTPConfirmationView(View):

    def get(self, request):
        if "otp_verification" not in request.session:
            return redirect("login")

        error = request.session.pop("otp_error", None)

        return render(
            request,
            "otp_conformation_page.html",
            {"error": error}
        )

    def post(self, request):
        if "otp_verification" not in request.session:
            return redirect("signup")

        entered_otp = request.POST.get("otp", "").strip()
        saved_otp = request.session.get("signup_otp")

        if entered_otp == saved_otp:
            signup_data = request.session.get("signup_data")
            user = User.objects.create_user(
                username=signup_data["username"],
                email=signup_data["email"],
                password=signup_data["password"]
            )

            UserProfile.objects.create(
                user=user,
                account_type=signup_data["account_type"]
            )

            Notification.objects.create(
                title="New User Registered",
                message=f"New {signup_data['account_type']} '{user.username}' registered.",
                notification_type="user"
            )

            request.session.pop("otp_verification", None)
            request.session.pop("signup_data", None)
            request.session.pop("signup_otp", None)
            request.session.pop("otp_error", None)
            return redirect("login")

        request.session["otp_error"] = "Invalid OTP. Please try again."
        return redirect("otp_conformation_page")


class ResendOTPView(View):

    def post(self, request):
        if "otp_verification" not in request.session or "signup_data" not in request.session:
            return redirect("signup")

        signup_data = request.session.get("signup_data")
        email = signup_data.get("email")
        otp = generate_otp()

        request.session["signup_otp"] = otp
        request.session.pop("otp_error", None)

        try:
            send_mail(
                "NivasMitra Signup Verification",
                f"Your NivasMitra verification OTP is: {otp}",
                None,
                [email],
                fail_silently=False,
            )
        except Exception:
            pass

        return redirect("otp_conformation_page")


class ExitOtpConformation(View):

    def get(self, request):
        request.session.pop("otp_verification", None)
        request.session.pop("signup_data", None)
        request.session.pop("signup_otp", None)
        request.session.pop("otp_error", None)
        return redirect("signup")
