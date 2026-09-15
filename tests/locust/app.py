from fastapi import FastAPI
import time

app = FastAPI()

@app.get("/")
def home():
    return {"message": "Home page"}

@app.get("/about")
def about():
    return {"message": "About page"}

@app.get("/products")
def products():
    return {"products": ["A", "B", "C"]}

@app.get("/contact")
def contact():
    return {"message": "Contact page"}

@app.get("/slow")
def slow():
    time.sleep(1)
    return {"message": "Slow response"}

@app.get("/health")
def health():
    return {
        "status": "ok",
        "message": "FastAPI is running"
    }