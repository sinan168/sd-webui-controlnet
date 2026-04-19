"""Entry point: python run.py"""

import uvicorn
from config import settings

if __name__ == "__main__":
    uvicorn.run(
        "server:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )
