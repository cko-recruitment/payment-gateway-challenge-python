from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Payment Gateway API")

    @app.get("/")
    async def ping() -> dict[str, str]:
        return {"app": "payment-gateway-api"}

    return app
