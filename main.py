from fastapi import FastAPI, Request, Form, Depends, HTTPException
from db import supabase, new_client
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse
from datetime import date, datetime, timezone

from pathlib import Path
from fastapi.staticfiles import StaticFiles
import os

app = FastAPI()
templates = Jinja2Templates(directory="templates")

BASE_DIR = Path(__file__).resolve().parent

app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


@app.get("/")
def root():
    return {"status": "running"}


@app.get("/health")
def root():
    return {"status": "ok"}


@app.get("/signup")
def signup_page(request: Request):
    return templates.TemplateResponse(request, "signup.html")


@app.post("/signup")
def signup(
    request: Request,
    first_name: str = Form(...),
    last_name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
):
    first_name = first_name.strip()
    last_name = last_name.strip()
    email = email.strip()

    if not first_name or not last_name:
        return templates.TemplateResponse(
            request, "signup.html",
            {"error": "First and last name are required"},
            status_code=400,
        )
    if "@" not in email:
        return templates.TemplateResponse(
            request, "signup.html",
            {"error": "Enter a valid email address"},
            status_code=400,
        )
    if len(password) < 8:
        return templates.TemplateResponse(
            request, "signup.html",
            {"error": "Password must be at least 8 characters"},
            status_code=400,
        )

    try:
        result = supabase.auth.sign_up({"email": email, "password": password})
    except Exception as e:
        print("SIGNUP ERROR:", e)
        if "already registered" in str(e).lower():
            message = "An account with this email already exists"
        else:
            message = "Could not create your account. Check your details and try again."
        return templates.TemplateResponse(
            request, "signup.html",
            {"error": message},
            status_code=400,
        )

    try:
        supabase.table("profiles").insert({
            "id": result.user.id,
            "first_name": first_name,
            "last_name": last_name,
        }).execute()
    except Exception as e:
        print("PROFILE INSERT ERROR:", e)
        return templates.TemplateResponse(
            request, "signup.html",
            {"error": "Your account was created but setup did not finish. Please contact support."},
            status_code=500,
        )

    return RedirectResponse("/login", status_code=303)


@app.get("/login")
def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html")


@app.post("/login")
def login(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
):

    try:
        result = supabase.auth.sign_in_with_password({"email": email, "password": password})
    except Exception as e:
        print("LOGIN ERROR:", e)
        return templates.TemplateResponse(
            request,
            "login.html",
            {"error": "Invalid email or password"},
            status_code=400,
        )         

    token = result.session.access_token
    response = RedirectResponse("/profile", status_code=303)
    # response.set_cookie("access_token", token, httponly=True)
    response.set_cookie("access_token", token, httponly=True, secure=COOKIE_SECURE)
    return response

    
def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    if not token:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    try:
        response = supabase.auth.get_user(token)
        user = response.user
    except Exception as e:
        print("AUTH CHECK ERROR:", e)
        user = None
    if user is None:
        raise HTTPException(status_code=303, headers={"Location": "/login"})
    return user


@app.get("/logout")
def logout():
    response = RedirectResponse("/login", status_code=303)
    response.delete_cookie("access_token")
    return response


def get_profile(user_id: str, token: str) -> dict:
    supabase.postgrest.auth(token)
    res = supabase.table("profiles").select("*").eq("id", user_id).execute()
    return res.data[0] if res.data else {}


def render_profile(request, user, profile, message=None, error=None,
                   pw_message=None, pw_error=None, status_code=200):
    return templates.TemplateResponse(
        request,
        "profile.html",
        {
            "email": user.email,
            "profile": profile,
            "skills_text": ", ".join(profile.get("skills") or []),
            "message": message,
            "error": error,
            "pw_message": pw_message,
            "pw_error": pw_error,
        },
        status_code=status_code,
    )


@app.get("/profile")
def profile_page(request: Request, user=Depends(get_current_user)):
    token = request.cookies.get("access_token")
    profile = get_profile(user.id, token)
    return render_profile(request, user, profile)


@app.post("/profile")
def update_profile(
    request: Request,
    user=Depends(get_current_user),
    first_name: str = Form(...),
    last_name: str = Form(...),
    headline: str = Form(""),
    age: str = Form(""),
    cgpa: str = Form(""),
    date_of_birth: str = Form(""),
    open_to_opportunities: bool = Form(False),
    skills: str = Form(""),
):
    errors = []

    # text
    first_name = first_name.strip()
    last_name = last_name.strip()
    headline = headline.strip()
    if not first_name or not last_name:
        errors.append("First and last name are required")
    if len(first_name) > 50 or len(last_name) > 50:
        errors.append("Names must be 50 characters or fewer")
    if len(headline) > 200:
        errors.append("Headline must be 200 characters or fewer")

    # integer
    age_val = None
    if age.strip():
        try:
            age_val = int(age)
            if not 16 <= age_val <= 100:
                errors.append("Age must be between 16 and 100")
        except ValueError:
            errors.append("Age must be a whole number")

    # real
    cgpa_val = None
    if cgpa.strip():
        try:
            cgpa_val = float(cgpa)
            if not 0 <= cgpa_val <= 5:
                errors.append("CGPA must be between 0 and 5")
        except ValueError:
            errors.append("CGPA must be a number")

    # date
    dob_val = None
    if date_of_birth.strip():
        try:
            d = date.fromisoformat(date_of_birth.strip())
            if d > date.today():
                errors.append("Date of birth cannot be in the future")
            else:
                dob_val = d.isoformat()
        except ValueError:
            errors.append("Date of birth is not a valid date")

    # array
    skills_list = [s.strip() for s in skills.split(",") if s.strip()]

    if errors:
        submitted = {
            "first_name": first_name,
            "last_name": last_name,
            "headline": headline,
            "age": age,
            "cgpa": cgpa,
            "date_of_birth": date_of_birth,
            "open_to_opportunities": open_to_opportunities,
            "skills": skills_list,
        }
        return render_profile(request, user, submitted, error=" | ".join(errors), status_code=400)

    token = request.cookies.get("access_token")
    supabase.postgrest.auth(token)
    try:
        res = (
            supabase.table("profiles")
            .update({
                "first_name": first_name,
                "last_name": last_name,
                "headline": headline or None,
                "age": age_val,
                "cgpa": cgpa_val,
                "date_of_birth": dob_val,
                "open_to_opportunities": open_to_opportunities,
                "skills": skills_list,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            })
            .eq("id", user.id)
            .execute()
        )
    except Exception as e:
        print("PROFILE UPDATE ERROR:", e)
        profile = get_profile(user.id, token)
        return render_profile(request, user, profile, error="Could not save your profile. Try again.", status_code=500)

    if not res.data:
        print("PROFILE UPDATE: no row changed (check RLS / token)")

    profile = get_profile(user.id, token)
    return render_profile(request, user, profile, message="Profile saved")


@app.post("/change-password")
def change_password(
    request: Request,
    user=Depends(get_current_user),
    old_password: str = Form(...),
    new_password: str = Form(...),
    confirm_password: str = Form(...),
):
    token = request.cookies.get("access_token")
    profile = get_profile(user.id, token)

    if new_password != confirm_password:
        return render_profile(request, user, profile, error="New passwords do not match", status_code=400)
    if len(new_password) < 8:
        return render_profile(request, user, profile, error="New password must be at least 8 characters", status_code=400)
    if new_password == old_password:
        return render_profile(request, user, profile, error="New password must be different from the old one", status_code=400)

    fresh = new_client()
    try:
        fresh.auth.sign_in_with_password({"email": user.email, "password": old_password})
    except Exception as e:
        print("OLD PASSWORD CHECK FAILED:", e)
        return render_profile(request, user, profile, error="Old password is incorrect", status_code=400)

    try:
        fresh.auth.update_user({"password": new_password})
    except Exception as e:
        print("PASSWORD UPDATE ERROR:", e)
        return render_profile(request, user, profile, error="Could not change your password. Try again.", status_code=500)

    return render_profile(request, user, profile, message="Password changed")

