from fastapi import APIRouter, status

from payment_gateway_api.api.schemas import (
    ErrorResponse,
    PaymentResponse,
    ProcessPaymentRequest,
    RejectedResponse,
)
from payment_gateway_api.service import PaymentService


def create_payments_router(service: PaymentService) -> APIRouter:
    router = APIRouter(prefix="/payments", tags=["payments"])

    @router.post(
        "",
        status_code=status.HTTP_201_CREATED,
        responses={
            status.HTTP_422_UNPROCESSABLE_CONTENT: {"model": RejectedResponse},
            status.HTTP_502_BAD_GATEWAY: {"model": ErrorResponse},
        },
    )
    async def process_payment(body: ProcessPaymentRequest) -> PaymentResponse:
        """Send the payment to the acquiring bank; the result is Authorized or Declined."""
        payment = await service.process(body.to_domain())
        return PaymentResponse.from_domain(payment)

    return router
