
from fastapi import FastAPI

from backend.api.routes import router
from backend.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    description="Assistant intelligent consacré à l’EMSI et à ses formations.",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.include_router(router)

from backend.monitoring import install_monitoring
install_monitoring(app)
