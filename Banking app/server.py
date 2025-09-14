from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3

app = Flask(__name__)

def get_connection():
    return sqlite3.connect("banking_system.db")

# --- Home Page ---
@app.route("/")
def home():
    return render_template("index.html")

# --- Check Balance ---
@app.route("/balance/<int:account_id>")
def check_balance(account_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM Accounts WHERE account_id = ?", (account_id,))
    result = cursor.fetchone()
    conn.close()
    if result:
        return jsonify({"account_id": account_id, "balance": result[0]})
    else:
        return jsonify({"error": "Account not found"}), 404

# --- Deposit ---
@app.route("/deposit", methods=["POST"])
def deposit():
    data = request.json
    account_id = data["account_id"]
    amount = data["amount"]

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Accounts SET balance = balance + ? WHERE account_id = ?", (amount, account_id))
    cursor.execute("INSERT INTO Transactions (account_id, type, amount) VALUES (?, ?, ?)",
                   (account_id, "Deposit", amount))
    conn.commit()
    conn.close()
    return jsonify({"message": f"Deposited {amount} successfully!"})

# --- Withdraw ---
@app.route("/withdraw", methods=["POST"])
def withdraw():
    data = request.json
    account_id = data["account_id"]
    amount = data["amount"]

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM Accounts WHERE account_id = ?", (account_id,))
    result = cursor.fetchone()

    if result and result[0] >= amount:
        cursor.execute("UPDATE Accounts SET balance = balance - ? WHERE account_id = ?", (amount, account_id))
        cursor.execute("INSERT INTO Transactions (account_id, type, amount) VALUES (?, ?, ?)",
                       (account_id, "Withdraw", amount))
        conn.commit()
        conn.close()
        return jsonify({"message": f"Withdrawn {amount} successfully!"})
    else:
        conn.close()
        return jsonify({"error": "Insufficient balance or account not found"}), 400

# Transfer Money
@app.route("/transfer", methods=["POST"])
def transfer_money():
    data = request.json
    sender_id = data["sender_id"]
    receiver_id = data["receiver_id"]
    amount = data["amount"]

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT balance FROM Accounts WHERE account_id = ?", (sender_id,))
    sender_balance = cursor.fetchone()
    cursor.execute("SELECT balance FROM Accounts WHERE account_id = ?", (receiver_id,))
    receiver_exists = cursor.fetchone()

    if not sender_balance:
        conn.close()
        return jsonify({"error": "Sender account not found"}), 404
    if not receiver_exists:
        conn.close()
        return jsonify({"error": "Receiver account not found"}), 404
    if sender_balance[0] < amount:
        conn.close()
        return jsonify({"error": "Insufficient funds"}), 400

    # Perform transfer
    cursor.execute("UPDATE Accounts SET balance = balance - ? WHERE account_id = ?", (amount, sender_id))
    cursor.execute("UPDATE Accounts SET balance = balance + ? WHERE account_id = ?", (amount, receiver_id))

    # Record transactions
    cursor.execute("INSERT INTO Transactions (account_id, type, amount) VALUES (?, ?, ?)",
                   (sender_id, "Transfer Out", amount))
    cursor.execute("INSERT INTO Transactions (account_id, type, amount) VALUES (?, ?, ?)",
                   (receiver_id, "Transfer In", amount))

    conn.commit()
    conn.close()
    return jsonify({"message": f"Transferred {amount} from Account {sender_id} to {receiver_id}"})

# Transaction History
@app.route("/transactions/<int:account_id>")
def show_transactions(account_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT type, amount, timestamp
        FROM Transactions
        WHERE account_id = ?
        ORDER BY timestamp DESC
    """, (account_id,))
    rows = cursor.fetchall()
    conn.close()

    history = [{"type": r[0], "amount": r[1], "timestamp": r[2]} for r in rows]
    return jsonify({"account_id": account_id, "transactions": history})


if __name__ == "__main__":

    app.run(debug=True)
