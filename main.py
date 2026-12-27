from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <title>Standalone Chat</title>
</head>
<body>
    <h1>Standalone Chat</h1>
</body>
</html>"""
