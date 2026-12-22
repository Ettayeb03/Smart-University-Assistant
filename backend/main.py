
from fastapi import FastAPI

from backend.api.routes import router
from backend.core.config import settings
from backend.monitoring import install_monitoring

app = FastAPI(
    title=settings.APP_NAME,
    description="Assistant intelligent consacré à l’EMSI et à ses formations.",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.include_router(router)


install_monitoring(app)
