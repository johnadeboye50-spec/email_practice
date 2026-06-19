# Email Verification Guide

This guide explains every line of the local email verification helper code in your project.
It is written so you can understand the logic, the environment settings, and how the verification link is built and sent.

---

## 1. Imports

```python
import os
import secrets
import smtplib
from email.message import EmailMessage
```

- `import os`
  - `os` is a built-in Python module for interacting with the operating system.
  - We use it to read environment variables, which is how we store secrets like SMTP credentials outside of the code.
  - Example: `os.environ.get('SMTP_USER')` reads the value of the `SMTP_USER` environment variable.

- `import secrets`
  - `secrets` is a Python module designed for generating secure random values.
  - It is better than `random` for security-related values like tokens.
  - Example: `secrets.token_urlsafe(32)` makes a random string that is safe to put in URLs.

- `import smtplib`
  - `smtplib` is the module used to send email over SMTP, the standard email protocol.
  - This is the connection layer between your app and the mail server.
  - We use it to open a connection, authenticate, and send email.

- `from email.message import EmailMessage`
  - `EmailMessage` is a helper class for building an email with a subject, from address, to address, and body.
  - It makes the email construction easy and clean.

---

## 2. `generate_email_token()`

```python
def generate_email_token():
    """Generate a secure random token for email verification."""
    return secrets.token_urlsafe(32)
```

- This function creates the verification token.
- `secrets.token_urlsafe(32)` generates a string with 32 bytes of randomness and encodes it in URL-safe characters.
- "URL-safe" means the token will not contain spaces or characters that break a URL.
- We need this token because it is the secret value that proves the user clicked the email link.
- In your app, you store this token on the user record and include it in the verification link.

---

## 3. `send_email(to_email, subject, body)`

```python
def send_email(to_email, subject, body):
    """Send a plain-text email via SMTP from a local environment.

    This version is intended for local development only. It reads SMTP
    credentials from environment variables so you can keep secrets out
    of source control and use a `.env` file locally.
    """
    host = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    port = int(os.environ.get("SMTP_PORT", "587"))
    user = os.environ.get("SMTP_USER")
    password = os.environ.get("SMTP_PASSWORD")
    sender = os.environ.get("SMTP_FROM") or user
    use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"

    if not host or not user or not password or not sender:
        print("SMTP not configured. Email not sent.")
        return False

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = sender
    msg["To"] = to_email
    msg.set_content(body)

    try:
        with smtplib.SMTP(host, port) as server:
            if use_tls:
                server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except Exception as exc:
        print(f"Email send failed: {exc}")
        return False
```

### Line-by-line explanation

- `host = os.environ.get("SMTP_HOST", "smtp.gmail.com")`
  - `os.environ` is a mapping of environment variables available to your program.
  - `get('SMTP_HOST', 'smtp.gmail.com')` means: read `SMTP_HOST`, and if it does not exist, use `smtp.gmail.com` as a default.
  - `host` is the mail server address. For Gmail, it is `smtp.gmail.com`.

- `port = int(os.environ.get("SMTP_PORT", "587"))`
  - `SMTP_PORT` is the port number used to connect to the mail server.
  - The `int(...)` turns the string value into a number.
  - `587` is the standard port for SMTP with TLS encryption.

- `user = os.environ.get("SMTP_USER")`
  - This is the username used to log in to the SMTP server.
  - For Gmail, it is usually your full email address.

- `password = os.environ.get("SMTP_PASSWORD")`
  - This is the password for the SMTP user.
  - In Gmail, this should be an app password if you have 2-step verification enabled.

- `sender = os.environ.get("SMTP_FROM") or user`
  - `SMTP_FROM` is the visible sender address in the email.
  - If it is not set, the code uses the SMTP username instead.
  - This is useful because sometimes the from address is the same as the login email.

- `use_tls = os.environ.get("SMTP_USE_TLS", "true").lower() == "true"`
  - This reads whether to use TLS encryption for the SMTP connection.
  - `lower() == "true"` turns values like `True` or `true` into a boolean.
  - TLS is secure and is required by Gmail on port 587.

- `if not host or not user or not password or not sender:`
  - This checks that the required settings are present.
  - If any are missing, the function prints a message and returns `False`.
  - That prevents the code from trying to send email with missing credentials.

- `msg = EmailMessage()`
  - Creates a new email object.
  - This object stores the subject, from, to, and body of the message.

- `msg["Subject"] = subject`
  - Sets the email subject.

- `msg["From"] = sender`
  - Sets who the email is from.

- `msg["To"] = to_email`
  - Sets the recipient address.

- `msg.set_content(body)`
  - Sets the plain-text content of the email.

### The `try` / `except` block

- `try:` begins a block of code that may fail.
- `with smtplib.SMTP(host, port) as server:` opens a connection to the SMTP server.
  - `with` ensures the connection is properly closed when the block ends.
- `if use_tls:` checks whether TLS should be enabled.
- `server.starttls()` upgrades the connection to encrypted TLS.
- `server.login(user, password)` logs in to the SMTP server.
- `server.send_message(msg)` sends the email.
- `return True` means the email was sent successfully.

- `except Exception as exc:` catches any error that happens inside the `try` block.
  - `Exception` is the base class for most errors.
  - `exc` is the object that contains details about the error.
- `print(f"Email send failed: {exc}")`
  - Prints the error message to the console.
  - Using `print()` is okay for local development because it is simple and visible in your terminal.
  - In a hosted app, you might use `app.logger.error(...)` instead because the logger records errors in structured logs.
- `return False` means the email did not send.

### Why use `try` / `except`?

- Email sending can fail for many reasons:
  - wrong username/password
  - network issues
  - Gmail blocking the login
  - wrong port settings
- If the code did not catch the error, the whole app would crash.
- `try` / `except` lets the app keep running and handle the failure gracefully.

---

## 4. `send_verification_message(to_email, verify_link, expiry_hours=24)`

```python
def send_verification_message(to_email, verify_link, expiry_hours=24):
    """Build and send a verification email with a confirmation link."""
    body = (
        "Welcome to LS Hospital.\n\n"
        "Please verify your email address by clicking the link below:\n"
        f"{verify_link}\n\n"
        f"This link expires in {expiry_hours} hours.\n"
    )
    return send_email(to_email, "Verify your email", body)
```

### What this does

- This function builds the text of the verification email.
- It puts the verification link into the message body.
- It then calls `send_email(...)` to deliver the mail.

### Line-by-line explanation

- `body = (...)`
  - The parentheses allow the string to span multiple lines without using `+`.
  - In Python, adjacent string literals are automatically joined.

- `"Welcome to LS Hospital.\n\n"`
  - `\n` is a newline character.
  - `\n\n` creates a blank line between paragraphs.
  - This makes the email easier to read.

- `f"{verify_link}\n\n"`
  - `f"..."` is an f-string, which allows inserting variables into the string.
  - `{verify_link}` is replaced with the actual URL.
  - The verification link is shown as text in the email.

- `f"This link expires in {expiry_hours} hours.\n"`
  - Shows the expiry duration inside the email.
  - This reminds the user the link is temporary.

- `return send_email(to_email, "Verify your email", body)`
  - Sends the message using the `send_email` helper.
  - The subject is set to "Verify your email".

### Why we use this separate function

- It separates message content from email transport logic.
- The route only needs to build the link and call this helper.
- This keeps the app easier to understand and maintain.

---

## 5. How the verification link works

The verification link contains the full HTTP address, not just the token.
For example:

```
http://localhost:5000/verify-email?token=abc123
```

- `http://localhost:5000` is the local app address.
- `/verify-email` is the verification route in your Flask app.
- `?token=abc123` passes the token as a query parameter.

This is how the code shows the HTTP link and not only the token.
When the user clicks it, their browser opens the link and sends the token back to your app.

### Why not just show the token?

- The user should not have to copy the token manually.
- A clickable link is easier and more reliable.
- The route uses the token to verify the user automatically.

### How it connects to your code

- Your Flask registration route generates the token and stores it.
- Your verify route reads `request.args.get('token')` from the link.
- The app compares the token from the URL with the token stored in the DB.
- If they match, the user is verified.

---

## 6. Local machine vs hosted online

### Local development

- The link usually starts with `http://localhost:5000`.
- Your app is running on your own computer.
- The SMTP connection is still to Gmail, but the HTTP link is local.
- This is perfect for practice.

### Hosted online (Render or other services)

- The link would become something like `https://your-app.onrender.com/verify-email?token=...`.
- `Render` gives your app a public URL.
- The same verification logic works, but the base URL changes.
- That is why the hosted version shows a Render link.

### What changed for local-only

- We removed hosting-dependent logic.
- We kept the SMTP settings simple and local.
- We still use Gmail SMTP, but we use environment variables and local URLs.

---

## 7. Why environment variables are important

- Environment variables keep secrets out of your code.
- If you put `SMTP_PASSWORD` in source control, anyone with access to the repo can see it.
- With a local `.env` file or your system environment, values stay private.
- Your code reads the variables with `os.environ.get(...)`.
- If a variable is missing, the code prints `SMTP not configured. Email not sent.`

Example of local `.env` values:

```text
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=yourgmail@gmail.com
SMTP_PASSWORD=your_app_password
SMTP_FROM=yourgmail@gmail.com
SMTP_USE_TLS=true
```

---

## 8. Why `print()` was used instead of `app.logger.error(...)`

- `print()` is simple and works in a local terminal.
- `app.logger.error(...)` is useful when you have a Flask app and want structured logs.
- In your practice environment, `print()` is enough to see errors immediately.
- In a production app, `app.logger.error()` would be better because the logs are collected by the framework.

If you later want, you can replace `print(...)` with `app.logger.error(...)` once you have the Flask app available in that helper.

---

## 9. `send_verification_email(user)` — detailed explanation

```python
def send_verification_email(user):
    token = Generate_email_token()
    user.email_verification_token = token
    user.email_verification_expires_at = datetime.utcnow() + timedelta(hours=24)
    db.session.commit()

    verify_link = (url_for("verify_user_email", token=token, _external=True))
    return send_verification_message(user.email,verify_link, expiry_hour=24)
```

Line-by-line:

- `def send_verification_email(user):`
  - Declares a helper function that accepts a `user` object (your SQLAlchemy model instance).

- `token = Generate_email_token()`
  - Calls the token generator to produce a secure, URL-safe token.
  - Note: in your helpers the function name was `generate_email_token` (lowercase). Make sure the imported name matches exactly; otherwise Python raises a `NameError`.

- `user.email_verification_token = token`
  - Stores the generated token on the `user` object (a model field).
  - This ties the token to the specific user in the database so you can verify ownership later.

- `user.email_verification_expires_at = datetime.utcnow() + timedelta(hours=24)`
  - Calculates and stores an expiry timestamp in UTC.
  - Using `utcnow()` avoids timezone surprises when your app is moved between hosts.
  - The expiry ensures the token is valid only for a limited time (24 hours here).

- `db.session.commit()`
  - Persists the changes (token and expiry) to the database.
  - Important: commit **before** sending the email so that if the process crashes after sending, the token is already stored and the user can retry if needed.

- `verify_link = url_for("verify_user_email", token=token, _external=True)`
  - `url_for` builds the URL to your verification route and attaches the token as a query parameter.
  - `_external=True` tells Flask to return an absolute URL (including scheme and host), e.g. `http://localhost:5000/verify-email?token=...`.
  - How Flask determines the host in that URL:
    - If the request is handled inside a normal request context (user triggered registration in the browser), Flask uses the current request's host (localhost when testing locally).
    - If you call `url_for(..., _external=True)` outside a request context (background job), Flask uses `SERVER_NAME` from your config to build the host — otherwise you'll get an error.
  - On Render or any hosted service, the host part becomes the public domain (e.g. `https://your-app.onrender.com`) so the emailed link points to the hosted app.

- `return send_verification_message(user.email, verify_link, expiry_hour=24)`
  - Calls the helper that composes the email body and hands it to your SMTP sender.
  - The helper typically returns a boolean (success/failure); this `return` passes that result back to the caller so the route could act on it.
  - Note: there is a small parameter name mismatch here: the helper in the guide uses `expiry_hours` (plural) while this call uses `expiry_hour=24` (singular). That will raise a `TypeError` unless fixed — check the exact parameter name in your `send_verification_message` function.

Behavior and practical notes:

- Persist first, send next: committing the token before sending ensures consistency between what you email and what is stored.
- Atomicity and failure handling: `send_verification_message` may fail (SMTP issues). Consider checking its return value and retrying or logging the failure; otherwise users may not receive an email but the token remains set.
- Single-use tokens: when the verify route uses the token successfully, delete or clear the token (and expiry) to prevent reuse.
- Token hashing (optional): storing tokens in plaintext is common for verification links, but for very high security you could store a hash of the token and compare hashes when the user submits the token. This prevents token leakage from DB backups.

Security and context:

- Use `datetime.utcnow()` for stable time comparisons and keep `email_verification_expires_at` in UTC.
- `url_for(..., _external=True)` relies on Flask request context or `SERVER_NAME` — for local testing you get `http://localhost:5000` automatically.
- When hosted, the same code will produce the hosted domain because Flask reads the request host or `SERVER_NAME` (this is why the email shows a Render link when running on Render).

Suggested small improvements (optional):

- Verify the helper name and parameter names match (`generate_email_token` vs `Generate_email_token`, `expiry_hours` vs `expiry_hour`).
- Check the boolean result from `send_verification_message(...)` and `flash()` or log failures so you can retry.
- After successful verification, clear the stored token and expiry to prevent reuse.

## 10. Summary

- `import os` reads environment variables.
- `import secrets` generates secure tokens.
- `import smtplib` sends email via SMTP.
- `EmailMessage` builds the email content.
- `send_email(...)` reads SMTP settings, constructs the message, and sends it.
- `try` / `except` prevents crashes when email sending fails.
- `send_verification_message(...)` creates the full email body and sends it.
- `\n` means a new line in plain-text email.
- The verification link includes the HTTP address so the user can click it.
- Local mode uses `localhost`; hosted mode would use a public host like Render.

## 10. `verify_user_email(token)` — detailed explanation

```python
@app.get('/user/verify-email/<token>')
def verify_user_email(token):
    if not token:
        flash('Invalid verification link.', category='error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(email_verification_token=token).first()
    if not user:
        flash('verification link is invalid or expired.', category='error')
        return redirect(url_for('login'))
    
    if user.emai_verified:
        flash('Email already verified pls login.',category='info')
        return redirect(url_for('login'))
    
    if user.email_verification_expires_at and user.email_verification_expires_at < datetime.utcnow():
        flash('Verification link expired. Please request a new one.')
        return redirect(url_for('login'))
    
    user.email_verified = True
    user.email_verified_at = datetime.utcnow()
    user.email_verification_token = None
    user.email_verification_expires_at = None
    db.session.commit()

    flash('Email verification successful, You can now login', category='success')
    return redirect(url_for('login'))
```

### What this route does

- This is the endpoint the user reaches when they click the verification link in their email.
- The token is part of the URL path (`<token>`), and Flask passes it into the function.

### Line-by-line explanation

- `@app.get('/user/verify-email/<token>')`
  - Creates a route that responds to GET requests only.
  - The `<token>` part of the URL becomes the `token` parameter in the function.

- `if not token:`
  - Guards against an empty or missing token.
  - If the link is bad, the user is redirected to login with an error.

- `user = User.query.filter_by(email_verification_token=token).first()`
  - Searches the database for a user whose stored verification token matches the token from the URL.
  - `first()` returns the first match or `None` if nothing matches.

- `if not user:`
  - This catches invalid, expired, or already-used tokens.
  - It is important even if you only expect one user.
  - If no user matches, the app redirects with an error.

- `if user.emai_verified:`
  - Checks whether the user is already verified.
  - This has a typo in your code; it should be `user.email_verified`.
  - If the user is already verified, they are told to login.

- `if user.email_verification_expires_at and user.email_verification_expires_at < datetime.utcnow():`
  - Checks whether the token has expired.
  - If the expiry time is in the past, the link is rejected.

- `user.email_verified = True`
  - Marks the user as verified.

- `user.email_verified_at = datetime.utcnow()`
  - Records the verification timestamp in UTC.

- `user.email_verification_token = None`
  - Clears the token so the same link cannot be reused.

- `user.email_verification_expires_at = None`
  - Clears the expiry timestamp too.

- `db.session.commit()`
  - Saves the changes to the database.

- `flash('Email verification successful, You can now login', category='success')`
  - Shows a success message to the user.

- `return redirect(url_for('login'))`
  - Sends the user back to the login page.

### Why each check matters

- `if not token:` prevents malformed or empty links from continuing.
- `if not user:` prevents invalid or reused tokens from being accepted.
- `if user.email_verified:` prevents redundant verification.
- `if email_verification_expires_at < datetime.utcnow():` enforces the time limit.

---

## 11. `resend_user_verification()` — detailed explanation

```python
@app.route('/user/resend-verification/', methods=['GET','POST'])
def resend_user_verification():
    if request.method == 'GET':
        email = (request.args.get('email' or '')).strip()
    else:
        email = (request.form.get('email' or '')).strip()
    
    if not email:
        flash('Please provide a valide email adress.', category='error')
        return redirect(url_for('login'))
    
    user = User.query.filter_by(email=email).first()
    if not user:
        flash('no user accound found with your email', category='error')
        return redirect(url_for('login'))
    
    if user.email_verified:
        flash('Email already verified, Please login', category='info')
        return redirect(url_for('login'))
    
    send_ok = send_verification_email(user)
    if send_ok:
        flash('Verification email sent, please check your inbox',category='success')
    else:
        flash('verification email could not be sent', category='error')

    return redirect(url_for('login'))
```

### What this route does

- Lets a user request a new verification email.
- Supports GET and POST requests.
- Looks up the user by email and resends the token if appropriate.

### Line-by-line explanation

- `if request.method == 'GET':`
  - For GET requests, the email is read from the URL query string.
  - Example: `/user/resend-verification/?email=me@example.com`

- `email = (request.args.get('email' or '')).strip()`
  - `request.args` holds URL query parameters.
  - `.strip()` removes spaces before and after the email.
  - Note: `request.args.get('email' or '')` is equivalent to `request.args.get('email', '')`.

- `else: email = (request.form.get('email' or '')).strip()`
  - For POST requests, the email comes from form data.

- `if not email:`
  - Validates that the user provided an email.
  - If not, it redirects back with an error.

- `user = User.query.filter_by(email=email).first()`
  - Looks for a user record with the given email.

- `if not user:`
  - This is good defensive programming even with one user.
  - It catches typos or invalid emails.
  - In a multi-user app, it also ensures the email belongs to an account.

- `if user.email_verified:`
  - If the user is already verified, there is no need to resend.

- `send_ok = send_verification_email(user)`
  - Calls your helper to generate a fresh token, store it, and send the email.

- `if send_ok:`
  - Shows success if the email was actually sent.

- `else:`
  - Shows an error if sending failed.

- `return redirect(url_for('login'))`
  - Sends the user back to login in every case.

### Is `if not user:` necessary?

- In multi-user apps, it is essential.
- In a single-user practice app, it is still useful because it handles invalid input properly.
- Without it, the app could crash later when it tries to use `user`.
- So yes, keep it. It makes your route safer and more reliable.

---

## 12. Summary

- `verify_user_email` checks the token, finds the user, verifies them, and clears the token.
- `resend_user_verification` validates the email, finds the user, and resends the verification link.
- `if not user:` is good practice even if you only have one user because it catches invalid input.
- Always clear the token after successful verification so the link cannot be reused.
- Local verification links use `localhost`; hosted links use the public host.

This guide now explains the full verify and resend flow for your local email verification practice project.
