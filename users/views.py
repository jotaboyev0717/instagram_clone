from .serializers import SignUpSerializer, LoginSerializer, LoginRefreshSaerializer, LogoutSerializer
from .models import User
from rest_framework.generics import CreateAPIView
from rest_framework.decorators import permission_classes
from rest_framework import permissions
from rest_framework.views import APIView
from datetime import datetime
from rest_framework.exceptions import ValidationError
from .models import DONE, NEW
from .models import CODE_VERIFIED
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from shared.utility import send_email, send_phone_number
from .models import VIA_EMAIL, VIA_PHONE
from rest_framework.generics import UpdateAPIView
from .serializers import ChangeUserInformation, ChangeUserPhotoSerializer
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from shared.utility import check_email_or_phone
from .serializers import ForgotPasswordSerializer
from rest_framework.permissions import AllowAny
from .serializers import ResetPasswordSerializer

class CreateUserView(CreateAPIView):
    queryset = User.objects.all()
    permission_classes = (permissions.AllowAny,)
    serializer_class = SignUpSerializer

class VerifyAPIView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request, *args, **kwargs):
        user = self.request.user
        code = self.request.data.get('code')

        self.check_verify(user, code)
        return Response({
            'status': 'success',
            'message': 'Code verified successfully',
            'access': user.token()['access'],
            'refresh': user.token()['refresh_token']
        })


    @staticmethod
    def check_verify(user, code):
        verifies = user.verify_codes.filter(expiration_time__gt=timezone.now(), code=code, is_confirmed=False)
        if not verifies.exists():
            raise ValidationError('Invalid code')
        else:
            verifies.update(is_confirmed=True)

        if user.auth_status == NEW:
            user.auth_status = CODE_VERIFIED
            user.save()
        return True

class GetNewVerificationCode(APIView):
    permission_classes = [IsAuthenticated, ]
    def get(self, request, *args, **kwargs):
        user = self.request.user
        self.check_verification(user)
        if user.auth_type == VIA_EMAIL:
            code = user.create_verify_code(VIA_EMAIL)
            send_email(user.email, code)
        elif user.auth_type == VIA_PHONE:
            code = user.create_verify_code(VIA_PHONE)
            send_phone_number(user.phone_number, code)
        else:
            raise ValidationError('Invalid auth type')
        return Response({
            'status': 'success',
            'message': 'Code sent successfully'
        })


    @staticmethod
    def check_verification(user):
        verifies = user.verify_codes.filter(expiration_time__gt=timezone.now(), is_confirmed=False)
        if verifies.exists():
            raise ValidationError('You have already verified your code')
        return True

class ChangeUserInformationView(UpdateAPIView):
    permission_classes = [IsAuthenticated, ]
    serializer_class = ChangeUserInformation
    http_method_names = ['put', 'patch']

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        super(ChangeUserInformationView, self).update(request, *args, **kwargs)
        return Response({
            'status': 'success',
            'message': 'User information updated successfully',
            'auth_status': self.request.user.auth_status
        }, status=200)

    def partial_update(self, request, *args, **kwargs):
        super(ChangeUserInformationView, self).partial_update(request, *args, **kwargs)
        return Response({
            'status': 'success',
            'message': 'User information updated successfully',
            'auth_status': self.request.user.auth_status
        }, status=200)

class ChangeUserPhotoView(APIView):
    permission_classes = [IsAuthenticated, ]


    def put(self, request, *args, **kwargs):
        serializer = ChangeUserPhotoSerializer(data=request.data)
        if serializer.is_valid():
            user = request.user
            serializer.update(user, serializer.validated_data)
            return Response({
                'status': 'success',
                'message': 'User photo updated successfully',
                'auth_status': user.auth_status
            })
        return Response(serializer.errors, status=400)

class LoginView(TokenObtainPairView):
    serializer_class = LoginSerializer

class LoginRefreshView(TokenRefreshView):
    serializer_class = LoginRefreshSaerializer

class LogOutView(APIView):
    serializer_class = LogoutSerializer
    permission_classes = [IsAuthenticated,]

    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=self.request.data)
        serializer.is_valid(raise_exception=True)
        try:
            refresh_token = self.request.data['refresh']
            token = RefreshToken(refresh_token)
            token.blacklist()
            return Response({
                'status': 'success',
                'message': 'User logged out successfully'
            }, status=205)
        except TokenError as e:
            raise Response(status=400)

class ForgotPasswordView(APIView):
    permission_classes = [AllowAny,]
    serializer_class = ForgotPasswordSerializer

        
    def post(self, request, *args, **kwargs):
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        email_or_phone = serializer.validated_data.get('email_or_phone')
        user = serializer.validated_data.get('user')
        if check_email_or_phone(email_or_phone) == 'phone':
            code = user.create_verify_code(VIA_PHONE)
            send_email(email_or_phone, code)
        else:
            code = user.create_verify_code(VIA_EMAIL)
            send_email(email_or_phone, code)
        return Response({
            'status': 'success',
            'message': 'Code sent successfully',
            'access': user.token()['access'],
            'refresh': user.token()['refresh_token']
                    }, status=200)

class ResetPasswordView(UpdateAPIView):
    permission_classes = [IsAuthenticated,]
    serializer_class = ResetPasswordSerializer
    http_method_names = ['put', 'patch']

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        response = super(ResetPasswordView, self).update(request, *args, **kwargs)
        try:
            user = User.objects.get(id=response.data.get('id'))

        except ObjectDoesNotExist as e:
            raise NotFound('User not found')
        return Response({
            'status': 'success',
            'message': 'Password reset successfully',
            'access': user.token()['access'],
            'refresh': user.token()['refresh_token']
                    }, status=200)
