from openai import APIStatusError

from app.llm.nvidia_client import generate_response


try:
    response = generate_response("Hello")
    print("Response:", response)

except APIStatusError as error:
    print("Error Type:", type(error).__name__)
    print("Status Code:", error.status_code)
    print("Request URL:", error.request.url)
    print("Error Body:", error.response.text)

except Exception as error:
    print("Error Type:", type(error).__name__)
    print("Error Message:", str(error))
