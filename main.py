from auth import hash_password, verify_password, generate_session_token, hash_session_token
from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import RedirectResponse, HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from database import get_all_properties, get_connection
import sqlite3

app = FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")

templates = Jinja2Templates(directory="templates")

@app.get("/")
def home():
    return {
        "property": "CyberSec Monopoly",
        "status": "Dynamic"
    }

@app.get("/search")
def search(request: Request, name: str = "stranger"):
    return templates.TemplateResponse(
        request=request,
        name="search.html",
        context={"name": name}
    )

@app.post("/search")
def search_post(request: Request, name: str = Form(...)):
    return templates.TemplateResponse(
        request=request,
        name="search.html",
        context={"name": name}
    )

@app.get("/properties")
def list_properties(request: Request):
    properties = get_all_properties()

    return templates.TemplateResponse(
        request=request,
        name="properties.html",
        context={"properties": properties}
    )

@app.post("/properties")
def create_property(
    name: str = Form(...),
    location: str = Form(...),
    price: int = Form(...)
):
    connection = get_connection()

    connection.execute(
        "INSERT INTO properties (name, location, price) VALUES (?, ?, ?)",
        (name, location, price)
    )

    connection.commit()
    connection.close()

    return RedirectResponse("/properties", status_code=303)

@app.get("/properties/{property_id}/edit")
def edit_property(request: Request, property_id: int):
    connection = get_connection()

    property = connection.execute(
        "SELECT * FROM properties WHERE id = ?",
        (property_id,)
    ).fetchone()

    connection.close()

    if property is None:
        raise HTTPException(status_code=404, detail="Property not found")

    return templates.TemplateResponse(
        request=request,
        name="edit_property.html",
        context={"property": property}
    )

@app.post("/properties/{property_id}/edit")
def update_property(
    property_id: int,
    name: str = Form(...),
    location: str = Form(...),
    price: int = Form(...)
):
    connection = get_connection()

    result = connection.execute(
        """
        UPDATE properties
        SET name = ?, location = ?, price = ?
        WHERE id = ?
        """,
        (name, location, price, property_id)
    )

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Property not found")

    return RedirectResponse("/properties", status_code=303)

@app.post("/properties/{property_id}/delete")
def delete_property(property_id: int):

    connection = get_connection()

    result = connection.execute(
        "DELETE FROM properties WHERE id = ?",
        (property_id,)
    )

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        raise HTTPException(
            status_code=404,
            detail="Property not found"
        )

    return RedirectResponse(
        "/properties",
        status_code=303
    )

@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="register.html",
        context={}
    )


@app.post("/register")
def register(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    if len(password) < 12:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Password must be at least 12 characters"}
        )

    password_hash = hash_password(password)

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users (username, password_hash)
            VALUES (?, ?)
            """,
            (username, password_hash)
        )
        connection.commit()

    except sqlite3.IntegrityError:
        return templates.TemplateResponse(
            request=request,
            name="register.html",
            context={"error": "Username already exists"}
        )

    finally:
        connection.close()

    return {"message": "Registration successful"}




@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={}
    )

@app.post("/login")
def login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...)
):
    connection = get_connection()

    user = connection.execute(
        "SELECT * FROM users WHERE username = ?",
        (username,)
    ).fetchone()

    connection.close()

    if user is None or not verify_password(password, user["password_hash"]):
        return templates.TemplateResponse(
            request=request,
            name="login.html",
            context={"error": "Invalid username or password"}
        )

    return {"message": "Login successful"}
