"""
Stripe Adapter for AgentWorld.
Accurate Stripe API emulation:
- Amounts strictly in minor units (cents / paisa)
- Form-encoded or JSON payload handling
- Idempotency key replay protection
- Proper Stripe error objects (type, code, param, message)
- World DB synchronization and domain event emission
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session
from .base import BaseAdapter, AdapterError
from ..world.models import Customer, Charge, Refund, Order


class StripeError(AdapterError):
    """Stripe-standard error object structure."""

    def __init__(
        self,
        message: str,
        error_type: str = "invalid_request_error",
        code: Optional[str] = None,
        param: Optional[str] = None,
        status_code: int = 400,
    ):
        details = {
            "type": error_type,
            "message": message,
        }
        if code:
            details["code"] = code
        if param:
            details["param"] = param
        super().__init__(message=message, code=code or error_type, status_code=status_code, details=details)


class StripeAdapter(BaseAdapter):
    """Stripe payment processing adapter."""

    def create_customer(
        self,
        name: str,
        email: str,
        phone: Optional[str] = None,
        currency: str = "PKR",
    ) -> Dict[str, Any]:
        """Create a new Stripe customer record."""
        if not email or "@" not in email:
            raise StripeError("Invalid email address", param="email", code="email_invalid")

        sim_time = self.get_sim_time()
        cus_id = f"cus_{uuid.uuid4().hex[:12]}"

        customer = Customer(
            id=cus_id,
            name=name,
            email=email,
            phone=phone,
            balance_minor=0,
            currency=currency.upper(),
            created_at_sim=sim_time,
        )
        self.session.add(customer)
        self.session.flush()

        res = {
            "id": customer.id,
            "object": "customer",
            "name": customer.name,
            "email": customer.email,
            "phone": customer.phone,
            "currency": customer.currency,
            "balance": customer.balance_minor,
            "created": customer.created_at_sim,
        }
        self.emit_event("stripe_customer_created", res)
        return res

    def retrieve_customer(self, customer_id: str) -> Dict[str, Any]:
        """Retrieve customer by ID."""
        customer = self.session.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise StripeError(f"No such customer: '{customer_id}'", code="resource_missing", status_code=404)
        return {
            "id": customer.id,
            "object": "customer",
            "name": customer.name,
            "email": customer.email,
            "balance": customer.balance_minor,
            "currency": customer.currency,
        }

    @staticmethod
    def _normalize_idempotency_key(idempotency_key: Optional[str]) -> Optional[str]:
        if idempotency_key is None:
            return None
        cleaned = idempotency_key.strip()
        if not cleaned:
            return None
        if len(cleaned) > 128:
            raise StripeError(
                "Idempotency key must be 128 characters or fewer",
                param="idempotency_key",
                code="parameter_invalid_string",
                status_code=400,
            )
        return cleaned

    def create_charge(
        self,
        customer_id: str,
        amount: int,  # in minor units
        currency: str = "PKR",
        order_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a charge against a customer."""
        if amount <= 0:
            raise StripeError("Amount must be greater than 0", param="amount", code="parameter_invalid_integer")

        normalized_key = self._normalize_idempotency_key(idempotency_key)

        # Idempotency check
        if normalized_key:
            existing = self.session.query(Charge).filter(Charge.idempotency_key == normalized_key).first()
            if existing:
                if (
                    existing.customer_id != customer_id
                    or existing.amount_minor != amount
                    or existing.currency != currency.upper()
                ):
                    raise StripeError(
                        "Keys for idempotent requests can only be used with the same parameters they were first used with.",
                        param="idempotency_key",
                        code="idempotency_error",
                        status_code=400,
                    )
                return self._format_charge(existing)

        customer = self.session.query(Customer).filter(Customer.id == customer_id).first()
        if not customer:
            raise StripeError(f"No such customer: '{customer_id}'", code="resource_missing", status_code=404)

        sim_time = self.get_sim_time()
        ch_id = f"ch_{uuid.uuid4().hex[:12]}"

        charge = Charge(
            id=ch_id,
            customer_id=customer_id,
            order_id=order_id,
            amount_minor=amount,
            currency=currency.upper(),
            status="succeeded",
            idempotency_key=normalized_key,
            created_at_sim=sim_time,
        )
        self.session.add(charge)
        self.session.flush()

        res = self._format_charge(charge)
        self.emit_event("stripe_charge_created", res)
        return res

    def retrieve_charge(self, charge_id: str) -> Dict[str, Any]:
        """Retrieve a charge by ID."""
        charge = self.session.query(Charge).filter(Charge.id == charge_id).first()
        if not charge:
            raise StripeError(f"No such charge: '{charge_id}'", code="resource_missing", status_code=404)
        return self._format_charge(charge)

    def create_refund(
        self,
        charge_id: str,
        amount: Optional[int] = None,  # in minor units; defaults to full remaining
        reason: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Refund a charge wholly or partially."""
        normalized_key = self._normalize_idempotency_key(idempotency_key)

        # Idempotency check
        if normalized_key:
            existing = self.session.query(Refund).filter(Refund.idempotency_key == normalized_key).first()
            if existing:
                if existing.charge_id != charge_id or (amount is not None and existing.amount_minor != amount):
                    raise StripeError(
                        "Keys for idempotent requests can only be used with the same parameters they were first used with.",
                        param="idempotency_key",
                        code="idempotency_error",
                        status_code=400,
                    )
                return self._format_refund(existing)

        charge = self.session.query(Charge).filter(Charge.id == charge_id).first()
        if not charge:
            raise StripeError(f"No such charge: '{charge_id}'", code="resource_missing", status_code=404)

        if charge.status not in ("succeeded", "refunded"):
            raise StripeError(
                f"Charge '{charge_id}' with status '{charge.status}' cannot be refunded.",
                code="charge_not_refundable",
                status_code=400,
            )

        # Calculate already refunded amount
        already_refunded = (
            self.session.query(func.coalesce(func.sum(Refund.amount_minor), 0))
            .filter(Refund.charge_id == charge.id, Refund.status == "succeeded")
            .scalar()
            or 0
        )
        max_refundable = charge.amount_minor - already_refunded

        if max_refundable <= 0:
            raise StripeError(
                f"Charge '{charge_id}' has already been fully refunded.",
                code="charge_already_refunded",
                status_code=400,
            )

        refund_amount = amount if amount is not None else max_refundable
        if refund_amount <= 0:
            raise StripeError("Refund amount must be greater than 0", param="amount", code="parameter_invalid_integer")

        if refund_amount > max_refundable:
            raise StripeError(
                f"Refund amount ({refund_amount}) exceeds max refundable amount ({max_refundable})",
                param="amount",
                code="amount_too_large",
                status_code=400,
            )

        sim_time = self.get_sim_time()
        re_id = f"re_{uuid.uuid4().hex[:12]}"

        refund = Refund(
            id=re_id,
            charge_id=charge.id,
            customer_id=charge.customer_id,
            amount_minor=refund_amount,
            currency=charge.currency,
            reason=reason or "requested_by_customer",
            status="succeeded",
            idempotency_key=normalized_key,
            created_at_sim=sim_time,
        )
        self.session.add(refund)

        # Update customer balance credit or order state
        customer = self.session.query(Customer).filter(Customer.id == charge.customer_id).first()
        if customer:
            customer.balance_minor += refund_amount

        # Update charge status if fully refunded
        if (already_refunded + refund_amount) >= charge.amount_minor:
            charge.status = "refunded"

        self.session.flush()

        res = self._format_refund(refund)
        self.emit_event(
            "stripe_refund_created",
            {
                **res,
                "customer_id": charge.customer_id,
                "order_id": charge.order_id,
            },
        )
        return res

    def _format_charge(self, charge: Charge) -> Dict[str, Any]:
        refunded_amount = (
            self.session.query(func.coalesce(func.sum(Refund.amount_minor), 0))
            .filter(Refund.charge_id == charge.id, Refund.status == "succeeded")
            .scalar()
            or 0
        )
        return {
            "id": charge.id,
            "object": "charge",
            "amount": charge.amount_minor,
            "amount_refunded": refunded_amount,
            "currency": charge.currency,
            "customer": charge.customer_id,
            "order_id": charge.order_id,
            "paid": True,
            "refunded": (charge.status == "refunded"),
            "status": charge.status,
            "created": charge.created_at_sim,
        }

    def _format_refund(self, refund: Refund) -> Dict[str, Any]:
        return {
            "id": refund.id,
            "object": "refund",
            "amount": refund.amount_minor,
            "currency": refund.currency,
            "charge": refund.charge_id,
            "reason": refund.reason,
            "status": refund.status,
            "created": refund.created_at_sim,
        }
