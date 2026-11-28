# Login and Signup App

A web app with signup, login, a protected profile page with typed fields, change password, and logout. Built with **Python + FastAPI + Supabase**.

**Demo:** [Live app](https://fastapi-supabase-auth-app.onrender.com/signup)
---

## Features

- **Signup**: server-side validation, duplicate-email handling, password hashed by Supabase Auth
- **Login**: one generic error message ("Invalid email or password"), session token stored in an `HttpOnly` cookie
- **Protected profile page**: only reachable when logged in, otherwise redirected to `/login`
- **Profile update** with a different data type per field, converted and validated on the server
- **Change password**: the old password is verified server-side before anything is updated
- **Logout**: deletes the cookie, and `/profile` is blocked again

## Tech stack

| Part | Choice |
|------|--------|
| Web framework | FastAPI |
| Server | Uvicorn |
| Auth and database | Supabase (Auth + Postgres) |
| Templates | Jinja2 |
| Config | python-dotenv (`.env`) |
| Package manager | uv |

## Project structure

```
app-py/
├── main.py            # all routes
├── db.py              # Supabase client (shared) + new_client() helper
├── templates/
│   ├── signup.html
│   ├── login.html
│   └── profile.html   # profile form + change password form
├── smoke_test.sh      # automated checks (curl)
├── .env               # secrets, NOT committed
└── .gitignore
```

## Routes

| Route | Method | Result |
|-------|--------|--------|
| `/signup` | GET | Signup form |
| `/signup` | POST | Create account and profile row, redirect to `/login` |
| `/login` | GET | Login form |
| `/login` | POST | Sign in, set cookie, redirect to `/profile` (400 on failure) |
| `/profile` | GET | Profile page (login required) |
| `/profile` | POST | Update profile fields (login required) |
| `/change-password` | POST | Change password (login required) |
| `/logout` | GET | Delete cookie, redirect to `/login` |

## Profile fields and data types

| Field | Type | Form input | Validation |
|-------|------|-----------|------------|
| first_name, last_name | text | text box | required, max 50 chars |
| headline | text | text box | max 200 chars |
| age | integer | number box | whole number, 16 to 100 |
| cgpa | real | number box (step 0.01) | 0 to 5 |
| date_of_birth | date | date picker | valid date, not in the future |
| open_to_opportunities | boolean | checkbox | unchecked treated as false |
| skills | text[] | comma-separated text box | split on commas, trimmed |
| updated_at | timestamptz | not in the form | set on every update |

Email and password live in Supabase Auth (`auth.users`), not in `profiles`.

## Security measures

- Passwords are **hashed by Supabase Auth**. The app never stores or sees a hash, and `profiles` has no password column.
- Queries go through the Supabase client, which uses **parameterized requests**. No SQL is built by joining strings.
- Output is **escaped by Jinja** (`{{ }}`), which prevents XSS.
- The user id comes from the **verified token**, never from a form field.
- The session cookie is `HttpOnly`, so page JavaScript cannot read it.
- Login failures show **one generic message**, so attackers cannot tell which emails exist.
- **Row Level Security** on `profiles`: users can only read and update their own row (`auth.uid() = id`).
- Secrets live in `.env`, which is listed in `.gitignore`. No admin (service role) key is used.
- Real error details are printed to the server terminal only, never shown to the user.

## Setup

### 1. Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. In **Project Settings > API**, copy the **Project URL** and the **anon key**.
3. In **Authentication > Providers > Email**, enable the Email provider, allow new sign-ups, and turn off **Confirm email** while developing.
4. In the **SQL Editor**, create the `profiles` table:

```sql
create table public.profiles (
  id uuid primary key references auth.users(id) on delete cascade,
  first_name text not null,
  last_name text not null,
  headline text,
  age integer check (age between 16 and 100),
  cgpa real check (cgpa between 0 and 5),
  date_of_birth date,
  open_to_opportunities boolean default false,
  skills text[],
  updated_at timestamptz default now()
);

alter table public.profiles enable row level security;

create policy "Users can insert their own profile"
  on public.profiles for insert
  with check (auth.uid() = id);

create policy "Users can read their own profile"
  on public.profiles for select
  using (auth.uid() = id);

create policy "Users can update their own profile"
  on public.profiles for update
  using (auth.uid() = id);
```

### 2. Project

```bash
git clone <your-repo-url>
cd <your-repo-folder>
uv sync
```

Create a `.env` file in the project root:

```
SUPABASE_URL=your-project-url
SUPABASE_KEY=your-anon-key
```

### 3. Run

```bash
uv run uvicorn main:app --reload
```

Open <http://127.0.0.1:8000/signup>.

## Testing

### Automated smoke test

With the server running in one terminal, run this in another:

```bash
bash smoke_test.sh
```

It runs 18 checks (signup, duplicate email, wrong and right login, protected route, profile update, invalid input, change password, logout). Each line prints `PASS` or `FAIL`. Delete the test account it creates in **Supabase > Authentication > Users** afterwards.

### Manual checklist

| # | Test | Expected result |
|---|------|-----------------|
| 1 | Sign up with a new email | User appears in Supabase; no plain-text password anywhere |
| 2 | Sign up again with the same email | Rejected with a friendly message |
| 3 | Log in with the correct password | Redirected to the profile page |
| 4 | Log in with a wrong password | Generic error, no cookie |
| 5 | Open `/profile` while logged out | Redirected to `/login` |
| 6 | Update all profile fields, then refresh | All values saved with the right types |
| 7 | Enter age -5, CGPA 9, a bad date | Rejected with friendly messages |
| 8 | Change password with a wrong old password | "Old password is incorrect" |
| 9 | New and confirm passwords do not match | Friendly rejection |
| 10 | Change password, log out, log in with the new one | Old password fails, new one works |
| 11 | Log out, press Back, revisit `/profile` | Blocked and redirected to `/login` |

## Known limitations

- The cookie is not marked `secure` because local development runs on plain HTTP. In production it should be set with HTTPS.
- Logout deletes the cookie but does not revoke the token, so a copied token stays valid until it expires.
- If the profile insert fails after Supabase creates the auth account, the account exists without a profile row. The user is told setup did not finish.
- The shared Supabase client signs users in on one object. That is fine for a small project, but a larger app should use a per-request client.


## Author

**Moshood Abdulganiyu**
Email: [abdulganiymoshood007@gmail.com](mailto:abdulganiymoshood007@gmail.com)
