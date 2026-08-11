from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated

from users.models import User
from users.serializers import (
    UserCreateSerializer,
    UserDetailSerializer,
    UserListSerializer,
    UserUpdateSerializer,
)


class UserListView(APIView):
    @extend_schema(
        responses={200: UserListSerializer(many=True)},
    )
    def get(self, request, format=None):
        """List all active users"""
        users = User.objects.filter(deleted_at__isnull=True)
        serializer = UserListSerializer(users, many=True)
        return Response(serializer.data)

    @extend_schema(
        request=UserCreateSerializer,
        responses={201: UserCreateSerializer},
    )
    def post(self, request, format=None):
        """Create a new user"""
        serializer = UserCreateSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class UserView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get_object(self, user_id):
        try:
            return User.objects.get(pk=user_id, deleted_at__isnull=True)
        except User.DoesNotExist:
            return None

    @extend_schema(
        responses={200: UserDetailSerializer},
    )
    def get(self, request, user_id, format=None):
        """Retrieve a user by ID"""
        user = self.get_object(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = UserDetailSerializer(user)
        return Response(serializer.data, status=status.HTTP_200_OK)

    @extend_schema(
        request=UserUpdateSerializer,
        responses={200: UserDetailSerializer},
    )
    def put(self, request, user_id, format=None):
        """Update a user"""
        user = self.get_object(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        serializer = UserUpdateSerializer(user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(UserDetailSerializer(user).data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request, user_id, format=None):
        """Soft delete a user"""
        user = self.get_object(user_id)
        if not user:
            return Response(
                {"message": "User not found"}, status=status.HTTP_404_NOT_FOUND
            )

        user.email = None
        user.deleted_at = timezone.now()
        user.save()

        return Response(
            {"message": "User deleted successfully"},
            status=status.HTTP_204_NO_CONTENT,
        )
