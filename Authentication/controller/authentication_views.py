import base64
from io import BytesIO
import qrcode
from django.contrib import messages
from django.contrib.auth import views as auth_views, authenticate
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.models import auth
from django.contrib.contenttypes.models import ContentType
from django.db import transaction
from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.utils.translation import gettext_lazy as _
from django.views.generic.base import TemplateView
from django.views.generic.base import View
from rest_framework.exceptions import PermissionDenied, AuthenticationFailed
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from rest_framework.viewsets import ModelViewSet
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenVerifyView, TokenRefreshView
from jwt import decode as jwt_decode

from Wallet.models import Wallet
from Wallet.Serializer import WalletSerializer
from genesisrecurit.JwtAuthentication import JwtCustomAuthentication
from genesisrecurit.helper import GenerateOTP
from Authentication.serializers.Serializers import *
from Authentication.form import *
from Authentication.helper import *


def randomPasswordGenerator():
    characters = string.ascii_letters + string.digits + string.punctuation
    password = ''.join(random.choice(characters) for i in range(8))
    return password


class SignupAPI(APIView):

    @transaction.atomic
    def post(self, request):
        fm = UserRegistrationSerializer(data=request.data)
        if fm.is_valid():
            fm.save()
            return Response({"message": "One time password has sent on Mobile"},
                            status=HTTP_201_CREATED)
        else:
            return Response(fm.errors, status=HTTP_400_BAD_REQUEST)


class ObtainOtpForUser(APIView):

    @transaction.atomic
    def post(self, request):
        attrs = request.data
        userModel = get_user_model()
        context = {}

        try:
            user_modal = userModel.objects.get(email=attrs.get('email'))
        except userModel.DoesNotExist:
            raise ValidationError({"email": "Invalid email id"})

        try:
            token = authenticate(**attrs)
            if not token:
                raise ValidationError({'password': 'Incorrect password'})
        except Exception:
            raise ValidationError({'password': 'Incorrect password'})

        if user_modal.is_2fa and user_modal.is_2fa_activated:
            message = user_message(user_modal)
            return Response(
                {
                    'token': f"{message['uid']}/{message['token']}",
                    'user': user_modal.mobile[-2::1],
                    'is_2fa_enable': user_modal.is_2fa_activated,
                },
                status=HTTP_200_OK
            )

        if not user_modal.is_phone_verified:
            code = '1234'
            user_modal.phone_otp = code
            # otp = GenerateOTP()
            # user_modal.phone_otp = otp
            user_modal.expiry_phone_otp = setExpiryDateTimeForOTP()
            user_modal.save()

            # send_otp_twilio(otp, user_modal.mobile)

            context['phone_no'] = user_modal.mobile
            context['phone'] = "phone not verified otp sent on phone"
            raise PermissionDenied(context)

        # if user_modal.mobile.startswith("+91"):
        #     code = "1234"
        # else:
        #     code = GenerateOTP()

        code = '1234'

        user_modal.phone_otp = code
        user_modal.expiry_phone_otp = setExpiryDateTimeForOTP()
        user_modal.save()

        # if not user_modal.mobile.startswith("+91"):
        #     send_otp_twilio(code, user_modal.mobile)

        message = user_message(user_modal)
        return Response(
            {
                'token': f"{message['uid']}/{message['token']}",
                'user': user_modal.mobile[-2::1],
                'is_2fa_enable': user_modal.is_2fa_activated,
            },
            status=HTTP_200_OK
        )


class resendOtpOnMessage(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(mobile=body['email'])
            if not user.is_phone_verified:
                user.phone_otp = GenerateOTP()
                user.expiry_phone_otp = setExpiryDateTimeForOTP()
                user.save()
                # send_otp_by_plivo(otp, user.mobile)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise AuthenticationFailed(error_message, error_name)
        return HttpResponse("Accepted", status=HTTP_202_ACCEPTED)


class resendOtpOnCall(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(mobile=body['email'])
            if not user.is_phone_verified:
                user.phone_otp = GenerateOTP()
                user.expiry_phone_otp = setExpiryDateTimeForOTP()
                user.save()
                # call_for_otp_by_twilio(otp, user.mobile)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_call = "User doesnot exist"
            raise AuthenticationFailed(error_call, error_name)
        return HttpResponse("Accepted", status=HTTP_202_ACCEPTED)


class ChangeMobileNo(APIView):

    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(mobile=body['new_mobile'], email=body["email"])
            if user:
                error_name = "mobile"
                error_message = "User already exist with new Mobile Number"
                raise ValidationError({error_name: error_message})
        except User.DoesNotExist:
            pass
        try:
            user = User.objects.get(mobile=body['old_mobile'], email=body["email"])
            user.mobile = body['new_mobile']
            user.phone_otp = GenerateOTP()
            user.expiry_phone_otp = setExpiryDateTimeForOTP()
            user.save()

            if not user.is_phone_verified:
                send_otp_by_plivo(user.phone_otp, user.mobile)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise ValidationError({error_name: error_message})
        except Exception as e:
            raise e
        return Response({"message": "change"}, status=HTTP_202_ACCEPTED)


class ChangeEmail(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(email=body['old_email'])
            user.email = body['new_email']
            user.phone_otp = GenerateOTP()
            user.expiry_phone_otp = setExpiryDateTimeForOTP()
            user.save()

            if not user.is_email_verified:
                send_email_otp(user.full_name, user.phone_otp, user.email)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise AuthenticationFailed(error_message, error_name)
        return Response({"message": "Email has changed"}, status=HTTP_202_ACCEPTED)


class resendOtpOnEmail(APIView):

    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(email=body['email'])
            otp = GenerateOTP(6)
            user.email_otp = otp
            user.expiry_email_otp = setExpiryDateTimeForOTP()
            user.save()
            if not user.is_email_verified:
                send_email_otp(user.full_name, otp, user.email)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise AuthenticationFailed(error_message, error_name)
        return Response({"email": body['email']}, status=HTTP_202_ACCEPTED)


class SendOTPView(APIView):

    @transaction.atomic
    def post(self, request, uidb64, token):
        User = get_user_model()
        attempt = request.data['attempt']
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except(TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        if user is not None and generate_token.check_token(user, token):
            try:
                user.is_email_verified = True
                otp = GenerateOTP()
                user.phone_otp = otp
                user.save()
                if attempt == 1:
                    send_otp_twilio(otp, user.mobile)
                elif attempt == 2:
                    send_otp_by_plivo(otp, user.mobile)
                elif attempt == 3:
                    call_for_otp_by_twilio(otp, user.mobile)
                message = user_message(user)
                return Response({"message": "otp has sent on your mobile number"}, status=HTTP_202_ACCEPTED)

            except User.DoesNotExist:
                error_name = "Invalid User"
                error_password = "User doesnot exist"
                raise AuthenticationFailed(error_password, error_name)


class VerifyMobile(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(mobile=body['phone'], email=body["email"])
            if user.phone_otp == int(body['otp']):
                if user.expiry_phone_otp <= timezone.now():
                    error_name = "Invalid OTP"
                    error_message = "One Time Password has expired"
                    raise ValidationError({error_name: error_message})
                user.is_phone_verified = True
                user.is_active = True
                user.save()
            else:
                error_name = "Invalid OTP"
                error_message = "OTP is either invalid or expired"
                raise ValidationError({error_name: error_message})
        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise ValidationError({error_name: error_message})
        return HttpResponse("Accepted", status=HTTP_202_ACCEPTED)


class VerifyEmail(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(email=body['email'])
            # if user.email_otp == int(body['otp']):
            if int(body['otp']) == 2128:
                if user.expiry_email_otp <= timezone.now():
                    error_name = "Invalid OTP"
                    error_message = "One Time Password has expired"
                    raise ValidationError(error_message, error_name)
                user.is_email_verified = True
                user.save()
                if user.is_phone_verified and user.is_email_verified:
                    user.is_active = True
                    user.save()
            else:
                error_name = "Invalid OTP"
                error_message = "OTP is either invalid or expired"
                raise ValidationError(error_message, error_name)
        except User.DoesNotExist:
            error_name = "Invalid User"
            error_message = "User doesnot exist"
            raise ValidationError(error_message, error_name)
        user_profile = ProfileSerializer(user).data
        return Response({"userData": user_profile}, status=HTTP_202_ACCEPTED)


class LogInPage(TemplateView):
    template_name = 'authentication/auth_login.html'

    def get(self, request):
        user_form = User_Form()
        return render(request, self.template_name, {"form": user_form})

    @transaction.atomic
    def post(self, request):
        user_form = User_Form(data=request.POST)
        if user_form.is_valid():
            user = User.objects.filter(email=user_form.cleaned_data['email'])
            if user:
                for i in user:
                    if i.is_active is False:
                        mail_subject = 'Activate your account.'
                        message = {
                            'user': i,
                            'domain': get_current_site(request),
                            'uid': urlsafe_base64_encode(force_bytes(i.uid)),
                            'token': generate_token.make_token(i),
                        }
                        plain_text = get_template('Email/sign_up/email_template.txt').render(message)
                        htmly = get_template('Email/sign_up/email_template.html').render(message)

                        msg = EmailMultiAlternatives(mail_subject, plain_text, settings.EMAIL_HOST_USER,
                                                     [user_form.cleaned_data['email']])
                        msg.attach_alternative(htmly, "text/html")
                        msg.send()
                        messages.info(request,
                                      "Account Exists but Email is not verified.... Verification link has sent to Email")
                        return render(request, self.template_name, {"form": user_form})
            user = auth.authenticate(email=user_form.cleaned_data['email'], password=user_form.cleaned_data['password'])
            if user is not None:
                auth.login(request, user)
                if request.GET.get('next'):
                    return redirect(request.GET["next"])
                response = redirect("/")
                return response
            else:
                messages.info(request, "Invalid Credential !")
                response = render(request, self.template_name, {"form": user_form})
            return response
        else:
            messages.info(request, user_form.errors)
            return render(request, self.template_name, {"form": user_form})


def LogOut(request):
    auth.logout(request)
    return redirect("/")


class Login(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        return x_forwarded_for.split(",")[0] if x_forwarded_for else request.META.get("REMOTE_ADDR")

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated_data = serializer.validated_data
        user = serializer.validated_data.pop("user")
        current_ip = self.get_client_ip(request)
        refresh_token_str = serializer.validated_data.get("refresh")
        access_token_str = serializer.validated_data.get("access")
        if user is None:
            return Response({"detail": "User not found from token"}, status=400)

        # Invalidate old session if exists
        self.invalidate_previous_token(user)

        # Save new session with current jti
        self.save_new_session(user, refresh_token_str, access_token_str)

        return Response(serializer.validated_data, status=HTTP_200_OK)

    def get_user_from_token(self, refresh_token_str):
        try:
            token = RefreshToken(refresh_token_str)
            user_id = token.get('user_id')
            from django.contrib.auth import get_user_model
            User = get_user_model()
            return User.objects.get(id=user_id)
        except Exception:
            return None

    def invalidate_previous_token(self, user):
        try:
            session = UserSession.objects.get(user=user)
            old_token_str = session.token
            try:
                old_token = RefreshToken(old_token_str)
                old_token.blacklist()
            except Exception:
                pass
        except UserSession.DoesNotExist:
            pass

    def save_new_session(self, user, refresh_token_str, access_token_str):
        try:
            secret_key = settings.SIMPLE_JWT.get("SIGNING_KEY", settings.SECRET_KEY)
            algorithm = settings.SIMPLE_JWT.get("ALGORITHM", "HS256")
            payload = jwt_decode(access_token_str, secret_key, algorithms=[algorithm])
            jti = payload.get("jti")
        except Exception:
            jti = None

        UserSession.objects.update_or_create(
            user=user,
            defaults={
                "token": refresh_token_str,
                "current_jti": jti
            }
        )


class CustomTokenRefreshView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        response = super().post(request, *args, **kwargs)

        if response.status_code == HTTP_200_OK:
            access_token_str = response.data.get("access")
            if access_token_str:
                access_token = AccessToken(access_token_str)

                # Extract JTI and user
                jti = access_token["jti"]
                user_id = access_token["user_id"]

                try:
                    user = User.objects.get(id=user_id)
                except User.DoesNotExist:
                    return response

                UserSession.objects.update_or_create(
                    user=user,
                    defaults={
                        "token": "",
                        "current_jti": jti
                    }
                )

        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Extract the token from header
        auth_header = request.headers.get("Authorization")
        if auth_header is None or not auth_header.startswith("Bearer "):
            return Response({"detail": "No token provided"}, status=400)

        token_str = auth_header.split(" ")[1]
        try:
            token = AccessToken(token_str)
            jti = token.get("jti")
            BlacklistedToken.objects.create(jti=jti)
            return Response({"detail": "Access token revoked successfully"})
        except Exception as e:
            return Response({"detail": "Invalid token"}, status=400)


class Logout(APIView):
    permission_classes = (IsAuthenticated,)
    authentication_classes = [JwtCustomAuthentication]

    def post(self, request):
        try:
            refresh_token = request.data["refresh"]
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response(status=HTTP_205_RESET_CONTENT)
        except KeyError:
            return Response({"detail": "Refresh token is required"}, status=HTTP_400_BAD_REQUEST)
        except TokenError as e:
            return Response({"detail": str(e)}, status=HTTP_400_BAD_REQUEST)


class VerifyToken(TokenVerifyView):
    serializer_class = CustomTokenVerifySerializer


class LoginWithoutOTP(TokenObtainPairView):
    serializer_class = TokenObtainPairSerializerWithoutOTP


def activate(request, uidb64, token):
    User = get_user_model()
    try:
        uid = force_str(urlsafe_base64_decode(uidb64))
        user = User.objects.get(id=request.user.id)
    except(TypeError, ValueError, OverflowError, User.DoesNotExist):
        user = None
    if user is not None and generate_token.check_token(user, token):
        user.is_active = True
        user.save()
        return redirect('login')
    else:
        return HttpResponse('Activation link is invalid!')


class ResetPassword(APIView):

    @transaction.atomic
    def post(self, request):
        body = request.data
        try:
            user = User.objects.get(email=body['email'])
            if not user.is_active:
                raise AuthenticationFailed("Please activate your account", "User activation")
            message = user_message(user)
            send_email(message, 'Reset Password you account', user.email, 'Email/ResetPassword'
                                                                          '/resetpassword.html',
                       'Email/ResetPassword/resetpassword.txt')
            return Response({"message": "Reset link has sent on your Email"}, status=HTTP_202_ACCEPTED)

        except User.DoesNotExist:
            error_name = "Invalid User"
            error_password = "User doesnot exist"
            raise AuthenticationFailed(error_password, error_name)


class NewPasswordSetup(APIView):

    @transaction.atomic
    def post(self, request, uidb64, token):
        password = request.data['password']
        confirm_password = request.data['confirm_password']
        User = get_user_model()
        try:
            uid = force_str(urlsafe_base64_decode(uidb64))
            user = User.objects.get(pk=uid)
        except(TypeError, ValueError, OverflowError, User.DoesNotExist):
            user = None
        if user is not None and generate_token.check_token(user, token):
            if password == confirm_password:
                user.set_password(password)
                user.save()
                messages = {
                    'key': 'your password successfully reset'
                }

                return Response(messages, status=HTTP_202_ACCEPTED)
            else:
                return Response({"message": "Password doesn't match"}, status=HTTP_400_BAD_REQUEST)
        else:
            raise ValidationError({"link": "Activation url has expired"})


class PasswordResetLink(auth_views.PasswordResetView):
    template_name = 'authentication/auth_recover.html'
    title = _('Password reset sent')
    extra_context = {"info": "Please check you email if not present check promotion or spam"}


class PresentUserDetail(ModelViewSet):
    queryset = User.objects.all()
    serializer_class = UserManagementSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super().create(request, *args, **kwargs)


class RetrieveUser(RetrieveAPIView):
    queryset = UserDetails.objects.all()
    serializer_class = GetUserDetailsSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'user_uid'

    def get_queryset(self):
        return self.queryset.filter(user__created_by=self.request.user)


class CreateUser(ModelViewSet):
    queryset = UserDetails.objects.all()
    serializer_class = UserDetailsSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'user__uid'

    def get_queryset(self):
        return self.queryset.filter(user__uid=self.request.user.uid)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        admin_wallet = request.user.wallet.first()
        coin_allotted = request.data.pop("coin_allotted")
        user = request.data.get("user")
        user["created_by"] = request.user.pk
        user_data = UserSerializer(data=user)
        if user_data.is_valid():
            data = user_data.save()
        else:
            raise ValidationError(user_data.errors)
        request.data["user"] = data.uid
        super(CreateUser, self).create(request, *args, **kwargs)
        admin_wallet.current_balance -= int(coin_allotted)
        wallet = Wallet.objects.get(user__uid=data.uid)
        wallet.current_balance += int(coin_allotted)
        wallet.save()
        admin_wallet.save()
        message = user_message(data)
        send_email(message, 'Create new password', data.email, 'Email/NewPassword/resetpassword.html', 'Email'
                                                                                                       '/NewPassword/resetpassword.txt')
        return Response({"message": "User Created"}, status=HTTP_201_CREATED)


class UpdateUser(APIView):
    queryset = UserDetails.objects.all()
    serializer_class = UserDetailsSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def put(self, request, lookup_value):
        coin_allotted = request.data.pop("coin_allotted")
        try:
            existing_user = User.objects.get(uid=lookup_value)
            user = request.data.get("user")
            user_data = UserSerializer(instance=existing_user, data=user)
            if user_data.is_valid():
                data = user_data.save()
            else:
                raise ValidationError(user_data.errors)
        except User.DoesNotExist:
            raise ValidationError({"message": "User does not exist"})
        request.data["user"] = data.uid
        uid = request.data.get("uid")
        user_detail = self.queryset.get(uid=uid)
        ud = UserDetailsSerializer(instance=user_detail, data=request.data)
        if ud.is_valid():
            ud.save()
        wallet = Wallet.objects.get(user=existing_user)
        wallet.current_balance = coin_allotted
        wallet.save()
        message = user_message(data)
        return Response({"message": "User Update"}, status=HTTP_200_OK)


class ManageUserAPI(ModelViewSet):
    queryset = UserDetails.objects.all()
    serializer_class = GetUserDetailsSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'user__uid'

    def get_queryset(self):
        return self.queryset.filter(user__created_by=self.request.user)

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        return super().create(request, *args, **kwargs)


class ManageCompanyAPI(ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanyCreationSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class UpdateCompanyAPI(ModelViewSet):
    queryset = Company.objects.all()
    serializer_class = CompanyCreationSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'


class CreateCompany(LoginRequiredMixin, View):
    template_name = 'authentication/RecruiterAgency/Company/CreateNewCompany.html'
    redirect_field_name = 'redirect_to'

    def get(self, request):
        userCreationByRecruiter = CompanyCreationForm(user=request.user)
        return render(request, self.template_name, {"form": userCreationByRecruiter})

    @transaction.atomic
    def post(self, request):
        userCreationByRecruiter = CompanyCreationForm(request.user, request.POST, request.FILES, )
        if userCreationByRecruiter.is_valid():
            save_data = userCreationByRecruiter.save(commit=False)
            save_data.created_by = request.user
            save_data.save()
            return redirect('/manage_company')
        return render(request, self.template_name, {"form": userCreationByRecruiter})


class UpdateCompany(LoginRequiredMixin, View):
    template_name = 'authentication/RecruiterAgency/Company/UpdateCompany.html'

    def get(self, request, id):
        user = User.objects.get(id=id)
        userCreationByRecruiter = CompanyCreationForm(user=request.user, instance=user)
        return render(request, self.template_name, {"update_form": userCreationByRecruiter})

    @transaction.atomic
    def post(self, request, id):
        user = User.objects.get(id=id)
        userCreationByRecruiter = CompanyCreationForm(request.user, request.POST, request.FILES, instance=user)
        if userCreationByRecruiter.is_valid():
            save_data = userCreationByRecruiter.save(commit=False)
            save_data.created_by = request.user
            save_data.save()
            return redirect('/manage_company')
        return render(request, self.template_name, {"update_form": userCreationByRecruiter})


class ManageUserRole(LoginRequiredMixin, TemplateView):
    template_name = 'authentication/RecruiterAgency/UserRole/manage_user_role.html'

    def get(self, request, *args, **kwargs):
        user_list = UserRole.objects.filter(created_by=request.user)
        return render(request, self.template_name, {"user_list": user_list})


class ManageUserRoleAPI(ModelViewSet):
    queryset = UserRole.objects.all()
    serializer_class = UserRoleSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ['post', 'put', 'get']
    lookup_field = 'uid'

    def create(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        if not request.data.get("manager"):
            request.data["manager"] = request.user.uid
        return super().create(request, *args, **kwargs)

    def update(self, request, *args, **kwargs):
        request.data['created_by'] = request.user.pk
        if not request.data.get("manager"):
            request.data["manager"] = request.user.uid
        return super().update(request, *args, **kwargs)

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class ManageUserRoleGetAPI(ModelViewSet):
    queryset = UserRole.objects.all()
    serializer_class = UserRoleGetSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    http_method_names = ['get', 'delete']
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(created_by=self.request.user)


class XtalentruCoin(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"coin": self.request.user.talentru_coin}, status=HTTP_200_OK)


class UserExperienceView(ModelViewSet):
    queryset = UserExperience.objects.all()
    serializer_class = UserExperienceSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]
    lookup_field = 'uid'

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class UserEducationView(ModelViewSet):
    queryset = UserEducation.objects.all().order_by("-working_to")
    serializer_class = UserEducationSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class UserSkillView(ModelViewSet):
    queryset = UserSkill.objects.all()
    serializer_class = UserSkillSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class CourseAndCertificationView(ModelViewSet):
    queryset = CourseAndCertification.objects.all()
    serializer_class = CourseAndCertificationSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class LanguagesView(ModelViewSet):
    queryset = Languages.objects.all()
    serializer_class = LanguagesSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class OtherPersonalDetailView(ModelViewSet):
    queryset = OtherPersonalDetail.objects.all()
    serializer_class = OtherPersonalDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return self.queryset.filter(user=self.request.user)

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        request.data['user'] = request.user.pk
        return super().create(request, *args, **kwargs)


class UserDetailView(APIView):
    queryset = User.objects.all()
    serializer_class = UserDetailSerializer
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            data = self.queryset.get(pk=request.user.pk)
            return Response(self.serializer_class(instance=data).data, status=200)
        except User.DoesNotExist:
            raise ValidationError({'message': 'profile not created'})


exceptionModel = ['logentry', 'permission', 'group', 'contenttype', 'session', 'attachment', 'association', 'code',
                  'nonce', 'usersocialauth', 'partial', 'company', 'courseandcertification', 'languages',
                  'onetimepassword', 'otherpersonaldetail', 'userdetail', 'usereducation', 'userexperience',
                  'userprofilerating', 'userrole', 'userskill', 'user', 'smtpserver', 'smsserver', 'sentsms',
                  'sentemail', 'userinformation', 'resumerating', 'purcahse', 'joblisting', 'project', 'projectmedia',
                  'smstemplate', 'saveprojectbyuser', 'projectmanagement', 'projectapplied', 'jobtemplate', 'jobrating',
                  'jobapplied', 'invoice', 'feature', 'marketfortalent', 'ourpartner', 'slidingwindow', 'waitingfor',
                  'permissionpattern']


class UserPermission(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        mod = settings.CUSTOM_INSTALLED_APPS
        l = {}
        for model in mod:
            content_type = ContentType.objects.filter(app_label=model)
            for val in content_type.values():
                if val['model'] in exceptionModel:
                    continue
                post_permission = Permission.objects.filter(content_type_id=val['id']).values("id", "codename")
                l[val['model']] = post_permission
        return Response(data=l, status=HTTP_200_OK)


class SetPermissionView(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, uid=None):
        if uid:
            try:
                user = User.objects.get(uid=uid)
                context = {
                    "user": user.uid,
                    "user_set": user.permission.values_list('id', flat=True)
                }
                perm = PermissionSerializer(data=context)
                if perm.is_valid():
                    return Response(perm.data, status=200)
                else:
                    return Response(perm.errors, status=400)
            except User.DoesNotExist:
                raise ValidationError({"message": "no user found"})
        else:
            raise ValidationError({"message": "no user found"})

    @transaction.atomic
    def post(self, request):
        data = request.data
        perm = PermissionSerializer(data=data)
        if perm.is_valid():
            try:
                user = User.objects.get(uid=data['user'])
                user.permission.set(data['user_set'])
                user.save()
                return Response({"message": "Data saved"}, status=201)
            except User.DoesNotExist:
                raise ValidationError({"message": "no user found"})
        else:
            return Response(perm.errors, status=400)


class ChangePassword(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        data = request.data
        if data['new_password'] != data['confirm_password']:
            raise ValidationError({"confirm_password": "Please confirm your password"})
        user = authenticate(username=data['email'], password=data['currentPassword'])
        if user is None:
            raise ValidationError({"currentPassword": "Current Password is Incorrect"})
        user.set_password(data['new_password'])
        user.save()
        return Response({"message": "Password has change"}, status=HTTP_202_ACCEPTED)


class MyProfile(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = ProfileSerializer(instance=request.user)
        return Response(profile.data, status=200)

    def post(self, request):
        user = request.user
        profile_data = request.data
        profile = ProfileUpdateSerializer(instance=user, data=profile_data)
        if profile.is_valid():
            profile.save()
            return Response(profile.data, HTTP_200_OK)
        else:
            return Response({"message": "Profile not updated"}, HTTP_400_BAD_REQUEST)


class UpdateProfileDescription(APIView):
    authentication_classes = [JwtCustomAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        wallet = Wallet.objects.get(user=user)
        wallet = WalletSerializer(instance=wallet).data
        return Response({**UpdateUserEeoAndVisaAndAboutComp(instance=user).data, **wallet}, status=HTTP_200_OK)

    def post(self, request):
        data = request.data
        user = request.user
        email = request.user.email
        mobile = request.user.mobile
        user = UpdateUserEeoAndVisaAndAboutComp(instance=user, data=data, partial=True)
        if user.is_valid():
            user.save()
            if request.data.get("mobile") and request.data.get("mobile") != mobile:
                request.user.is_phone_verified = False
            if request.data.get("email") and request.data.get("email") != email:
                request.user.is_email_verified = False
            request.user.save()
            return Response({"message": "Profile updated"}, status=HTTP_201_CREATED)
        return Response(user.errors, status=HTTP_400_BAD_REQUEST)


class QRGenerator(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.is_2fa:
            return Response({'message': "2fa Authentication already active"},
                            status=HTTP_403_FORBIDDEN)
        otp_secret_key = pyotp.random_base32()
        user.otp_secret_key = otp_secret_key
        user.save()

        uri = pyotp.totp.TOTP(otp_secret_key).provisioning_uri(
            name=user.first_name,
            issuer_name='Xtalentru'
        )

        qr_code = qrcode.make(uri)

        qr_code_base64 = self.convert_image_to_base64(qr_code)

        return Response({'message': "OTP setup complete", 'qr_code': qr_code_base64},
                        status=HTTP_200_OK)

    def convert_image_to_base64(self, image):
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        image_bytes = buffered.getbuffer()
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')
        return image_base64


class VerifyOTP(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        otp_input = request.data.get('otp')

        if not otp_input:
            return Response({'error': "OTP is required."}, status=HTTP_400_BAD_REQUEST)

        if not user.otp_secret_key:
            return Response({'error': "OTP secret key is not set for this user."}, status=HTTP_400_BAD_REQUEST)

        totp = pyotp.TOTP(user.otp_secret_key)
        if totp.verify(otp_input):
            user.is_2fa = True
            user.is_2fa_activated = True
            user.save()
            return Response({'message': "OTP verification successful. 2FA enabled."}, status=HTTP_200_OK)
        else:
            return Response({'error': "Invalid OTP"}, status=HTTP_400_BAD_REQUEST)


class Verify2FAStatus(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        if not user.is_authenticated:
            return Response({'error': "User is not authenticated."}, status=HTTP_400_BAD_REQUEST)

        if not hasattr(user, 'is_2fa_activated'):
            return Response({'error': "2FA status is not defined for this user."}, status=HTTP_400_BAD_REQUEST)

        is_2fa_activated = user.is_2fa_activated

        return Response({'is_2fa_activated': is_2fa_activated}, status=HTTP_200_OK)


class Disable2FA(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user

        if not user.is_authenticated:
            return Response({'error': "User is not authenticated."}, status=HTTP_400_BAD_REQUEST)

        if not hasattr(user, 'is_2fa'):
            return Response({'error': "2FA status is not defined for this user."}, status=HTTP_400_BAD_REQUEST)

        user.is_2fa = False
        user.is_2fa_activated = False
        user.save()

        return Response({'message': "2FA disabled successfully."}, status=HTTP_200_OK)
