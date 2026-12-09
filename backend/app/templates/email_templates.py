from app.security.otp_security import validate_otp


def build_verification_email(otp: str) -> str:

    if not validate_otp(otp):

        raise ValueError("Invalid verification code.")

    return f"""
    <!DOCTYPE html>
    <html lang="en">

    <body style="
        margin:0;
        padding:30px 15px;
        background:#0b1220;
        font-family:Arial,sans-serif;
        color:#e2e8f0;
    ">

        <div style="
            max-width:520px;
            margin:auto;
            padding:32px;
            background:#111c2b;
            border:1px solid #253449;
            border-radius:16px;
        ">

            <h1 style="color:#2dd4bf;">
                QueryMind AI
            </h1>

            <h2>Verify your email address</h2>

            <p style="line-height:1.7;color:#94a3b8;">
                Welcome to QueryMind AI.
                Use the verification code below to
                activate your account.
            </p>

            <div style="
                margin:28px 0;
                padding:24px;
                background:#0b1220;
                border:1px solid #2dd4bf;
                border-radius:12px;
                text-align:center;
                font-size:34px;
                font-weight:bold;
                letter-spacing:10px;
                color:#2dd4bf;
            ">
                {otp}
            </div>

            <p style="color:#94a3b8;">
                This code expires in 10 minutes.
            </p>

            <p style="color:#94a3b8;line-height:1.7;">
                Never share this verification code
                with anyone. If you did not request
                this code, you can ignore this email.
            </p>

            <hr style="border:1px solid #253449;">

            <p style="
                text-align:center;
                font-size:12px;
                color:#94a3b8;
            ">
                Enterprise Database Intelligence Platform
                <br><br>
                &copy; 2026 QueryMind AI.
                All rights reserved.
            </p>

        </div>

    </body>

    </html>
    """
