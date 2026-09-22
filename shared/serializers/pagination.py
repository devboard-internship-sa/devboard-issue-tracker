from rest_framework import serializers


class PaginationQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(
        min_value=1, max_value=100, default=20, required=False
    )
    offset = serializers.IntegerField(min_value=0, default=0, required=False)


class PaginatedSerializer(serializers.Serializer):
    total = serializers.IntegerField()
    limit = serializers.IntegerField()
    offset = serializers.IntegerField()
