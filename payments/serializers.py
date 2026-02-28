from rest_framework import serializers

from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "user",
            "order",
            "amount",
            "provider",
            "status",
            "transaction_id",
            "created_at",
        ]
        read_only_fields = ["id", "user", "amount", "transaction_id", "created_at"]

    def validate_order(self, value):
        request = self.context["request"]
        if value.user_id != request.user.id:
            raise serializers.ValidationError("You can only pay for your own orders.")
        return value

    def create(self, validated_data):
        order = validated_data["order"]
        return Payment.objects.create(
            user=self.context["request"].user,
            order=order,
            amount=order.total_amount,
            provider=validated_data.get("provider", "dummy"),
            status="paid",
            transaction_id=f"TXN-{order.id}",
        )
