import sys
import os
from dotenv import load_dotenv

load_dotenv()

def get_machine_hash():
    machine_hash = os.getenv("MACHINEID")
    return machine_hash


#  Allowed machine hashes
AUTHORIZED_HASHES = {
    "df9eb63a339c4fe9cd8f6fe50c81c01a2cccf7d5df28cc8e7340c93220419189",  # Client 1
    "54dd107ba19f6d37ff7490e85c7537c45fb1a9755460588991fa02647bb79a62",  # Client 2
}

# License check BEFORE running FastAPI
if get_machine_hash() not in AUTHORIZED_HASHES:
    print("❌ Unauthorized machine. Contact support for a valid license.")
    sys.exit(1)

from fastapi import FastAPI
from backend.routes import userRoute, propertyRoute, statsRoute, refereshTraining

app = FastAPI(
    title="Property Remarks Generator API",
    description=(
        "API for generating AI-powered property descriptions.\n\n"
        "Supported tones:\n"
        "- luxury\n"
        "- family_friendly\n"
        "- investor\n"
        "- minimalist_modern\n"
        "- professional\n"
        "- creative\n"
        "- seo_optimized"
    ),
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.include_router(userRoute.router, prefix="/api")
app.include_router(propertyRoute.router, prefix="/api")
app.include_router(statsRoute.router, prefix="/api")
app.include_router(refereshTraining.router, prefix="/api")


# # @app.on_event("shutdown")
# # def shutdown_event():

# #     print("[INFO] Shutting down scheduler...")
# #     scheduler.shutdown()

# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
