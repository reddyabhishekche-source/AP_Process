from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse


class APException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(APException):
    def __init__(self, resource: str, resource_id: str | int):
        super().__init__(f"{resource} '{resource_id}' not found", status_code=404)


class DuplicateInvoiceError(APException):
    def __init__(self, invoice_number: str, vendor_id: int):
        super().__init__(
            f"Duplicate invoice detected: number='{invoice_number}' for vendor_id={vendor_id}",
            status_code=409,
        )


class ValidationError(APException):
    def __init__(self, message: str):
        super().__init__(message, status_code=422)


class InvalidStatusTransitionError(APException):
    def __init__(self, current: str, target: str):
        super().__init__(
            f"Cannot transition invoice from '{current}' to '{target}'",
            status_code=409,
        )


class ERPSyncError(APException):
    def __init__(self, message: str):
        super().__init__(f"ERP sync failed: {message}", status_code=502)


class UnauthorizedError(APException):
    def __init__(self, message: str = "Not authorized"):
        super().__init__(message, status_code=403)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(APException)
    async def ap_exception_handler(request: Request, exc: APException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message},
        )
