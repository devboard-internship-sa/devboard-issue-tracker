from rest_framework import serializers

# --- PROJECT ACTIVITY FEED ---


class ActivityPaginationQuerySerializer(serializers.Serializer):
    limit = serializers.IntegerField(
        required=False,
        default=20,
        min_value=20,
        max_value=100,
        help_text="Number of items to return (20-100)",
    )
    skip = serializers.IntegerField(
        required=False,
        default=0,
        min_value=0,
        help_text="Offset to skip items for pagination",
    )


class ActivityFeedItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    event_type = serializers.CharField()
    actor_id = serializers.CharField(allow_null=True, required=False, default=None)
    title = serializers.CharField()
    body = serializers.CharField()
    ticket_ids = serializers.ListField(
        child=serializers.CharField(), required=False, default=list
    )
    ticket_keys = serializers.ListField(
        child=serializers.CharField(), required=False, default=list
    )
    occurred_at = serializers.DateTimeField()
    payload = serializers.DictField(allow_null=True, required=False, default=None)


class PaginatedActivityFeedResponseSerializer(serializers.Serializer):
    project_id = serializers.UUIDField()
    total = serializers.IntegerField()
    limit = serializers.IntegerField()
    skip = serializers.IntegerField()
    items = ActivityFeedItemSerializer(many=True)


# --- TICKET ACTIVITY FEED ---


class TicketActivityItemSerializer(serializers.Serializer):
    id = serializers.CharField()
    event_type = serializers.CharField()
    actor_id = serializers.CharField(allow_null=True, required=False, default=None)
    title = serializers.CharField()
    body = serializers.CharField()
    occurred_at = serializers.DateTimeField()
    external_url = serializers.CharField(allow_null=True, required=False, default=None)
    payload = serializers.DictField(allow_null=True, required=False, default=None)


class PaginatedTicketActivityResponseSerializer(serializers.Serializer):
    ticket_id = serializers.UUIDField()
    ticket_key = serializers.CharField()
    total = serializers.IntegerField()
    limit = serializers.IntegerField()
    skip = serializers.IntegerField()
    items = TicketActivityItemSerializer(many=True)


# --- VELOCITY REPORT ---


class SprintVelocityRequestSerializer(serializers.Serializer):
    sprint_id = serializers.UUIDField(required=False, default=None)
    limit = serializers.IntegerField(
        required=False, default=10, min_value=1, max_value=50
    )
    offset = serializers.IntegerField(required=False, default=0, min_value=0)


class SprintVelocityItemSerializer(serializers.Serializer):
    sprint_id = serializers.UUIDField()
    sprint_name = serializers.CharField()
    completed_points = serializers.IntegerField()


class PaginatedVelocityReportSerializer(serializers.Serializer):
    items = SprintVelocityItemSerializer(many=True)
    total = serializers.IntegerField()
    limit = serializers.IntegerField()
    offset = serializers.IntegerField()


# --- PROJECT SUMMARY


class DailyProjectSummaryItemSerializer(serializers.Serializer):
    todo_count = serializers.IntegerField()
    in_progress_count = serializers.IntegerField()
    done_count = serializers.IntegerField()
    points_completed = serializers.IntegerField()
    snapshot_date = serializers.DateField()


# --- USER ACTIVITY REPORT ---


class UserActivityQuerySerializer(serializers.Serializer):
    user_id = serializers.UUIDField(required=False, default=None)
    since = serializers.DateField(required=False, default=None)
    until = serializers.DateField(required=False, default=None)

    def validate(self, attrs):
        since = attrs.get("since")
        until = attrs.get("until")

        if since and until and since > until:
            raise serializers.ValidationError(
                {"since": "'since' date cannot be after 'until' date."}
            )

        return attrs


class DailyUserActivityItemSerializer(serializers.Serializer):
    date = serializers.DateField()
    tickets_created = serializers.IntegerField()
    tickets_completed = serializers.IntegerField()
    comments_added = serializers.IntegerField()


class UserActivityTotalsSerializer(serializers.Serializer):
    user_id = serializers.UUIDField()
    tickets_created = serializers.IntegerField()
    tickets_completed = serializers.IntegerField()
    comments_added = serializers.IntegerField()
    daily_breakdown = DailyUserActivityItemSerializer(
        many=True, allow_null=True, required=False, default=None
    )


class UserActivityReportResponseSerializer(serializers.Serializer):
    project_id = serializers.UUIDField()
    since = serializers.DateField()
    until = serializers.DateField()
    users = UserActivityTotalsSerializer(many=True)


# --- BURNDOWN REPORT ---


class BurndownReportQuerySerializer(serializers.Serializer):
    sprint_id = serializers.UUIDField(required=True)


class BurndownPointSerializer(serializers.Serializer):
    date = serializers.DateField()
    remaining_points = serializers.IntegerField(
        allow_null=True, required=False, default=None
    )
    ideal_points = serializers.FloatField()


class BurndownReportResponseSerializer(serializers.Serializer):
    project_id = serializers.UUIDField()
    sprint_id = serializers.UUIDField()
    sprint_name = serializers.CharField()
    status = serializers.CharField()
    total_points = serializers.IntegerField()
    start_date = serializers.DateField()
    end_date = serializers.DateField()
    data = BurndownPointSerializer(many=True)


# --- CHAT ---


class ChatRequestSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=1000)


class ChatResponseSerializer(serializers.Serializer):
    reply = serializers.CharField()
