# main.py

# Import necessary modules from FastAPI and Pydantic
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

# --- 1. Application Setup ---
# Create an instance of the FastAPI application.
# This 'app' object will be used to define all the API endpoints.
app = FastAPI(
    title="Simple Bank API",
    description="A demonstration API for handling user authentication and bank transfers.",
    version="1.0.0",
)

# --- 2. In-Memory Database ---
# we use a simple Python dictionary as a database.

fake_db = {
    "ali": {"name": "ali", "pin_number": "1234", "bank_balance": 1000.0},
    "ahmed": {"name": "ahmed", "pin_number": "5678", "bank_balance": 500.0},
    "sara": {"name": "sara", "pin_number": "9876", "bank_balance": 200.0},
}

# --- 3. Pydantic Models (Data Shapes) ---
# Pydantic models define the structure and data types of the request bodies.
# FastAPI uses these models for data validation, conversion, and documentation.

class AuthDetails(BaseModel):
    """Model for user authentication, requiring name and PIN."""
    name: str
    pin_number: str

class TransferRequest(BaseModel):
    """Model for a bank transfer request."""
    sender_name: str
    sender_pin: str
    recipient_name: str
    amount: float

# --- 4. Helper Functions ---

def get_user_from_db(name: str):
    """
    A helper function to retrieve a user from the 'fake_db'.
    It performs a case-insensitive search.
    """
    user = fake_db.get(name.lower())
    if not user:
        # If the user is not found, raise an HTTP 404 error.
        raise HTTPException(status_code=404, detail="User not found")
    return user

# --- 5. API Endpoints ---

@app.get("/")
def read_root():
    """A simple root endpoint to welcome users."""
    return {"message": "Welcome to the Bank API. Go to /docs for the API documentation."}

@app.post("/authenticate/")
async def authenticate(auth_details: AuthDetails):
    """
    Authenticates a user by checking their name and PIN.
    If successful, it returns the user's account details.
    """
    # Retrieve the user from the database.
    user = get_user_from_db(auth_details.name)
    
    # Check if the provided PIN matches the one in the database.
    if user["pin_number"] != auth_details.pin_number:
        # If the PIN is incorrect, raise an HTTP 401 Unauthorized error.
        raise HTTPException(status_code=401, detail="Invalid PIN number")
    
    # If authentication is successful, return a confirmation message and user details.
    return {
        "message": f"Authentication successful for {user['name']}.",
        "user_details": {
            "name": user["name"],
            "bank_balance": user["bank_balance"],
        }
    }

@app.post("/bank-transfer/")
async def bank_transfer(transfer_details: TransferRequest):
    """
    Handles the bank transfer from a sender to a recipient.
    It validates the transaction and provides a summary upon completion.
    """
    # Step 1: Authenticate the sender to ensure they are authorized.
    sender = get_user_from_db(transfer_details.sender_name)
    if sender["pin_number"] != transfer_details.sender_pin:
        raise HTTPException(status_code=401, detail="Invalid sender PIN number")

    # Step 2: Verify that the recipient exists in the database.
    recipient = get_user_from_db(transfer_details.recipient_name)

    # Step 3: Validate the transaction details.
    # Check if the sender has enough money for the transfer.
    if sender["bank_balance"] < transfer_details.amount:
        raise HTTPException(status_code=400, detail="Insufficient funds")
        
    # Also, ensure the transfer amount is a positive number.
    if transfer_details.amount <= 0:
        raise HTTPException(status_code=400, detail="Transfer amount must be positive")

    # Step 4: Perform the transfer.
    # In a real database, this block would be an atomic transaction to ensure data integrity.
    sender["bank_balance"] -= transfer_details.amount
    recipient["bank_balance"] += transfer_details.amount

    # Step 5: Re-authenticate the recipient to get their updated account details.
    # This fulfills the requirement to show the recipient's balance after the transfer.
    # We call the 'authenticate' function directly, which is simpler and more efficient
    # than making a new HTTP request to our own API.
    try:
        auth_data = AuthDetails(name=recipient["name"], pin_number=recipient["pin_number"])
        # Since 'authenticate' is an async function, we must 'await' it.
        recipient_auth_result = await authenticate(auth_data)
    except HTTPException as e:
        # This would indicate an unexpected internal problem if the check fails.
        # For example, if the user was deleted between the get() and this call.
        raise HTTPException(status_code=500, detail=f"Internal authentication check failed for recipient: {e.detail}")

    # Step 6: Return a summary of the transaction and the recipient's new details.
    return {
        "transfer_summary": {
            "sender": sender["name"],
            "recipient": recipient["name"],
            "amount_transferred": transfer_details.amount,
            "sender_new_balance": sender["bank_balance"],
        },
        "recipient_account_details": recipient_auth_result
    }