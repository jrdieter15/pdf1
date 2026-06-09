from fastapi import FastAPI
from .api import routes

app = FastAPI(title="PDF Resizer")
app.include_router(routes.router)

@app.get("/health")
def health():
    return {"status": "ok"}
