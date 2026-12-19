# ==============================================
# Banking System - Main file
# Step 2: Account create karna (savings/current + PIN)
# Step 3: Customer login (account number + PIN)
# Step 4: Deposit, withdraw, balance (transaction save hoti hai)
# Step 5: Transfer (ek account se doosre account me paise bhejna)
# Step 6: Transaction history / statement (mini + full)
# Step 7: Savings account par monthly interest
# Step 8: Admin login (saare accounts dekhna, interest rate badalna, sabko interest dena)
# Step 8B: 3 galat PIN par account lock, admin unlock karta hai
# Pehle setup_db.py chala lena (bank.db banane ke liye)
# ==============================================

import sqlite3      # database ke liye
import hashlib      # PIN ko hash (scramble) karne ke liye
import random       # random account number banane ke liye
import math         # number sahi hai ya nahi check karne ke liye
from datetime import datetime   # transaction ki date/time ke liye


# Kitni galat PIN ke baad account lock hoga
MAX_ATTEMPTS = 3


# Database se connection banane ka chhota function
def get_connection():
    return sqlite3.connect("bank.db")


# PIN ko seedha save nahi karte, uska hash save karte hain.
def hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


# Transaction history me ek entry likhne ka function (deposit/withdraw sab yahi use karenge)
def save_transaction(cursor, number, trans_type, amount, balance_after):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO transactions (account_number, type, amount, balance_after, date) VALUES (?, ?, ?, ?, ?)",
        (number, trans_type, amount, balance_after, now)
    )


# Kisi account ka abhi ka balance database se nikalne ka function
def get_balance(number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM accounts WHERE account_number = ?", (number,))
    balance = cursor.fetchone()[0]
    conn.close()
    return balance


# ---------------- Step 2: Account create ----------------
def create_account():
    print("\n--- Create New Account ---")

    name = input("Holder name: ").strip()
    if name == "":
        print("Name khali nahi ho sakta.")
        return

    acc_type = input("Account type (savings/current): ").strip().lower()
    if acc_type != "savings" and acc_type != "current":
        print("Account type sirf 'savings' ya 'current' ho sakta hai.")
        return

    pin = input("Set 4-digit PIN: ").strip()
    if not (pin.isdigit() and len(pin) == 4):
        print("PIN exactly 4 digits ka hona chahiye.")
        return

    try:
        opening = float(input("Opening balance: "))
    except ValueError:
        print("Balance number me dalo.")
        return
    # isfinite: 'nan' ya 'inf' jaisi ajeeb values ko rokta hai
    if not math.isfinite(opening) or opening < 0:
        print("Balance sahi number hona chahiye (negative nahi).")
        return
    opening = round(opening, 2)     # sirf 2 decimal tak

    conn = get_connection()
    cursor = conn.cursor()

    # Unique 8-digit account number banao
    while True:
        number = str(random.randint(10000000, 99999999))
        cursor.execute("SELECT 1 FROM accounts WHERE account_number = ?", (number,))
        if cursor.fetchone() is None:
            break

    cursor.execute(
        "INSERT INTO accounts (account_number, holder_name, account_type, pin, balance) VALUES (?, ?, ?, ?, ?)",
        (number, name, acc_type, hash_pin(pin), opening)
    )

    if opening > 0:
        save_transaction(cursor, number, "opening", opening, opening)

    conn.commit()
    conn.close()

    print("Account ban gaya!")
    print("Aapka Account Number:", number, "(ise yaad rakhna)")


# ---------------- Step 3 + 8B: Login aur Account Lock ----------------
# Kisi account ki abhi tak ki galat PIN ginti (record nahi hai to 0)
def get_failed_attempts(number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT failed FROM login_attempts WHERE account_number = ?", (number,))
    row = cursor.fetchone()
    conn.close()
    if row is None:
        return 0
    return row[0]


# Galat PIN ginti save karo (0 karne ka matlab reset / unlock)
def set_failed_attempts(number, count):
    conn = get_connection()
    cursor = conn.cursor()
    # INSERT OR REPLACE: row nahi hai to bana do, hai to badal do
    cursor.execute("INSERT OR REPLACE INTO login_attempts (account_number, failed) VALUES (?, ?)", (number, count))
    conn.commit()
    conn.close()


# 3 (ya zyada) galat PIN ho chuki hain to account locked hai
def is_locked(number):
    return get_failed_attempts(number) >= MAX_ATTEMPTS


# Login sahi hua to account number return karta hai, nahi to None
def login():
    print("\n--- Customer Login ---")
    number = input("Account number: ").strip()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT holder_name, pin FROM accounts WHERE account_number = ?", (number,))
    row = cursor.fetchone()      # (naam, hashed_pin) ya None
    conn.close()

    if row is None:
        print("Account nahi mila.")
        return None

    holder_name = row[0]
    saved_pin = row[1]

    # Pehle check karo: account lock to nahi hai? Lock hai to PIN poochhte hi nahi.
    if is_locked(number):
        print("Ye account LOCK hai (" + str(MAX_ATTEMPTS) + " baar galat PIN dala gaya tha). Admin se unlock karwao.")
        return None

    while True:
        pin = input("Enter PIN: ").strip()
        if hash_pin(pin) == saved_pin:
            set_failed_attempts(number, 0)      # sahi PIN: galat ginti wapas 0
            print("Login successful! Welcome,", holder_name)
            return number

        # Galat PIN: ginti 1 badhao aur DATABASE me save karo
        # (database me isliye ki program band karke dobara chalane se bhi ginti na bhoole)
        failed = get_failed_attempts(number) + 1
        set_failed_attempts(number, failed)
        left = MAX_ATTEMPTS - failed
        if left > 0:
            print("Galat PIN!", left, "mauke bache hain.")
        else:
            print("Galat PIN! Account LOCK ho gaya. Admin se unlock karwao.")
            return None


# ---------------- Step 4: Deposit aur Withdraw ----------------
def deposit(number):
    try:
        amount = float(input("Deposit amount: "))
    except ValueError:
        print("Amount number me dalo.")
        return
    if not math.isfinite(amount) or amount <= 0:
        print("Amount 0 se zyada hona chahiye.")
        return
    amount = round(amount, 2)

    new_balance = round(get_balance(number) + amount, 2)

    conn = get_connection()
    cursor = conn.cursor()
    # 1) balance update karo   2) transaction likho   -> dono ek saath commit honge
    cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, number))
    save_transaction(cursor, number, "deposit", amount, new_balance)
    conn.commit()
    conn.close()

    print("Deposited", amount, "| New balance:", new_balance)


def withdraw(number):
    try:
        amount = float(input("Withdraw amount: "))
    except ValueError:
        print("Amount number me dalo.")
        return
    if not math.isfinite(amount) or amount <= 0:
        print("Amount 0 se zyada hona chahiye.")
        return
    amount = round(amount, 2)

    balance = get_balance(number)

    # Overdraft protection: balance se zyada paise nahi nikal sakte
    if amount > balance:
        print("Insufficient balance! Available:", balance)
        return

    new_balance = round(balance - amount, 2)

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, number))
    save_transaction(cursor, number, "withdraw", amount, new_balance)
    conn.commit()
    conn.close()

    print("Withdrew", amount, "| New balance:", new_balance)


# ---------------- Step 5: Transfer ----------------
def transfer(number):
    receiver = input("Receiver account number: ").strip()

    # Apne aap ko paise nahi bhej sakte
    if receiver == number:
        print("Apne hi account me transfer nahi ho sakta.")
        return

    try:
        amount = float(input("Transfer amount: "))
    except ValueError:
        print("Amount number me dalo.")
        return
    if not math.isfinite(amount) or amount <= 0:
        print("Amount 0 se zyada hona chahiye.")
        return
    amount = round(amount, 2)

    # Ek hi connection me sab kaam karenge, taaki sab ek saath commit ho
    conn = get_connection()
    cursor = conn.cursor()

    # Receiver ka account dhundo
    cursor.execute("SELECT holder_name, balance FROM accounts WHERE account_number = ?", (receiver,))
    receiver_row = cursor.fetchone()
    if receiver_row is None:
        print("Receiver account nahi mila.")
        conn.close()
        return

    # Sender ka balance dekho
    cursor.execute("SELECT balance FROM accounts WHERE account_number = ?", (number,))
    sender_balance = cursor.fetchone()[0]
    if amount > sender_balance:
        print("Insufficient balance! Available:", sender_balance)
        conn.close()
        return

    new_sender_balance = round(sender_balance - amount, 2)
    new_receiver_balance = round(receiver_row[1] + amount, 2)

    # Sender se paise kaato, receiver ko do, dono ki history likho.
    # Ye 4 kaam ek saath commit hote hain: ya to sab honge, ya koi nahi.
    cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_sender_balance, number))
    cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_receiver_balance, receiver))
    save_transaction(cursor, number, "transfer to " + receiver, amount, new_sender_balance)
    save_transaction(cursor, receiver, "transfer from " + number, amount, new_receiver_balance)
    conn.commit()
    conn.close()

    print("Transfer successful!", amount, "bheje gaye", receiver_row[0], "ko.")
    print("Aapka new balance:", new_sender_balance)


# ---------------- Step 6: Statement ----------------
# limit = kitni latest transactions dikhani hain (None matlab saari)
def show_statement(number, limit):
    conn = get_connection()
    cursor = conn.cursor()

    # Account ki basic details nikalo (header ke liye)
    cursor.execute("SELECT holder_name, account_type, balance FROM accounts WHERE account_number = ?", (number,))
    name, acc_type, balance = cursor.fetchone()

    if limit is None:
        # Full statement: saari transactions, purani se nayi
        cursor.execute(
            "SELECT date, type, amount, balance_after FROM transactions WHERE account_number = ? ORDER BY id",
            (number,))
        rows = cursor.fetchall()
    else:
        # Mini statement: latest 'limit' transactions lo (nayi se purani), fir ulta karke purani se nayi dikhao
        cursor.execute(
            "SELECT date, type, amount, balance_after FROM transactions WHERE account_number = ? ORDER BY id DESC LIMIT ?",
            (number, limit))
        rows = cursor.fetchall()
        rows.reverse()
    conn.close()

    # Table ki total chaudai (characters me)
    width = 82
    line = "=" * width

    print("\n" + line)
    print("ACCOUNT STATEMENT".center(width))
    print(line)
    print("Holder  :", name)
    print("Account :", number, "(" + acc_type + ")")
    print("Balance :", balance)
    print(line)

    if len(rows) == 0:
        print("Koi transaction nahi hui abhi tak.")
    else:
        # Header: har column ke beech " | " laga hai taaki alag-alag dikhe
        # :<16 = 16 jagah left se, :>10 = 10 jagah right se
        print(f"{'Date & Time':<16} | {'Description':<22} | {'Debit':>10} | {'Credit':>10} | {'Balance':>12}")
        print("-" * width)

        total_debit = 0
        total_credit = 0

        for row in rows:
            date, trans_type, amount, balance_after = row

            date = date[:16]    # seconds hata do: 2026-12-19 17:42

            # Description ko padhne layak banao
            if trans_type == "opening":
                description = "Opening balance"
            else:
                description = trans_type.capitalize()    # "transfer to 123" -> "Transfer to 123"

            # Paise aaye to CREDIT column me, gaye to DEBIT column me (doosra column khali rehta hai)
            debit_text = ""
            credit_text = ""
            if trans_type in ("opening", "deposit", "interest") or trans_type.startswith("transfer from"):
                credit_text = format(amount, ".2f")
                total_credit += amount
            else:
                debit_text = format(amount, ".2f")
                total_debit += amount

            print(f"{date:<16} | {description:<22} | {debit_text:>10} | {credit_text:>10} | {balance_after:>12.2f}")

        print("-" * width)
        # Neeche total: kitna gaya (debit) aur kitna aaya (credit)
        print(f"{'TOTAL':<16}   {'':<22}   {total_debit:>10.2f}   {total_credit:>10.2f}")
    print(line)


# ---------------- Step 7: Interest ----------------
# Interest rate ko ek 'settings' table me rakhte hain (Step 8 me admin ise badal payega).
# Ye function table banata hai (agar nahi hai) aur default rate 4.0 daalta hai.
def ensure_settings():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value REAL NOT NULL)")
    # Step 8: admin ka password (hash me) is table me rahega
    cursor.execute("CREATE TABLE IF NOT EXISTS admin (username TEXT PRIMARY KEY, password TEXT NOT NULL)")
    # Step 8B: har account ki galat PIN ginti (3 hote hi account lock)
    cursor.execute("CREATE TABLE IF NOT EXISTS login_attempts (account_number TEXT PRIMARY KEY, failed INTEGER NOT NULL)")
    # INSERT OR IGNORE: agar interest_rate pehle se hai to kuch nahi karega
    cursor.execute("INSERT OR IGNORE INTO settings (name, value) VALUES ('interest_rate', 4.0)")
    conn.commit()
    conn.close()


# Abhi ka interest rate (saal ka %) nikalo
def get_interest_rate():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE name = 'interest_rate'")
    rate = cursor.fetchone()[0]
    conn.close()
    return rate


# Monthly interest = balance x (saal ka rate / 100) / 12
def calculate_monthly_interest(balance, rate):
    return round(balance * rate / 100 / 12, 2)


# Ek account ko is mahine ka interest dena.
# Return karta hai (True/False, message) -> True matlab interest mil gaya
def apply_interest(number):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT account_type, balance FROM accounts WHERE account_number = ?", (number,))
    acc_type, balance = cursor.fetchone()

    # Interest sirf savings account par
    if acc_type != "savings":
        conn.close()
        return False, "Interest sirf savings account par milta hai."

    # Is mahine ka interest pehle mil chuka hai? (date '2026-12-...' se shuru hogi)
    this_month = datetime.now().strftime("%Y-%m")
    cursor.execute(
        "SELECT 1 FROM transactions WHERE account_number = ? AND type = 'interest' AND date LIKE ?",
        (number, this_month + "%"))
    if cursor.fetchone() is not None:
        conn.close()
        return False, "Is mahine ka interest aapko pehle hi mil chuka hai."

    rate = get_interest_rate()
    interest = calculate_monthly_interest(balance, rate)
    if interest <= 0:
        conn.close()
        return False, "Balance kam hai, interest 0.00 banta hai."

    new_balance = round(balance + interest, 2)
    cursor.execute("UPDATE accounts SET balance = ? WHERE account_number = ?", (new_balance, number))
    save_transaction(cursor, number, "interest", interest, new_balance)
    conn.commit()
    conn.close()

    return True, "Interest " + format(interest, ".2f") + " mil gaya! (rate " + str(rate) + "% saal)  New balance: " + str(new_balance)


# Login ke baad ka menu
def customer_menu(number):
    while True:
        print("\n===== CUSTOMER MENU =====")
        print("1. Check balance")
        print("2. Deposit")
        print("3. Withdraw")
        print("4. Transfer")
        print("5. Mini statement (last 5)")
        print("6. Full statement")
        print("7. Collect monthly interest (savings)")
        print("8. Logout")
        choice = input("Enter choice (1-8): ").strip()

        if choice == "1":
            print("Aapka balance:", get_balance(number))
        elif choice == "2":
            deposit(number)
        elif choice == "3":
            withdraw(number)
        elif choice == "4":
            transfer(number)
        elif choice == "5":
            show_statement(number, 5)
        elif choice == "6":
            show_statement(number, None)
        elif choice == "7":
            ok, message = apply_interest(number)
            print(message)
        elif choice == "8":
            print("Logged out.")
            break
        else:
            print("Invalid choice! Try again.")


# ---------------- Step 8: Admin ----------------
# Admin login. Sahi hua to True, nahi to False return karta hai.
def admin_login():
    print("\n--- Admin Login ---")
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT password FROM admin WHERE username = 'admin'")
    row = cursor.fetchone()

    # Pehli baar: admin password abhi set nahi hai, to abhi set karwao
    if row is None:
        print("Admin password abhi set nahi hai. Pehle naya password set karo.")
        new_password = input("Naya admin password (kam se kam 6 characters): ").strip()
        if len(new_password) < 6:
            print("Password kam se kam 6 characters ka hona chahiye.")
            conn.close()
            return False
        if input("Password dobara likho: ").strip() != new_password:
            print("Dono password match nahi hue.")
            conn.close()
            return False
        cursor.execute("INSERT INTO admin (username, password) VALUES ('admin', ?)", (hash_pin(new_password),))
        conn.commit()
        conn.close()
        print("Admin password set ho gaya! Login successful.")
        return True

    conn.close()
    saved_password = row[0]

    # Password ke 3 mauke
    for attempt in range(3):
        password = input("Admin password: ").strip()
        if hash_pin(password) == saved_password:
            print("Admin login successful!")
            return True
        left = 2 - attempt
        if left > 0:
            print("Galat password!", left, "mauke bache hain.")
        else:
            print("Galat password! Admin login band.")
    return False


# Saare accounts ki list dikhao
def view_all_accounts():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT account_number, holder_name, account_type, balance FROM accounts ORDER BY account_number")
    rows = cursor.fetchall()
    conn.close()

    width = 74
    print("\n" + "=" * width)
    print("ALL ACCOUNTS".center(width))
    print("=" * width)
    if len(rows) == 0:
        print("Abhi koi account nahi bana.")
    else:
        print(f"{'Account No':<12} | {'Holder':<22} | {'Type':<8} | {'Balance':>12} | {'Status':<7}")
        print("-" * width)
        total = 0
        locked_count = 0
        for row in rows:
            number, name, acc_type, balance = row
            if is_locked(number):
                status = "LOCKED"
                locked_count += 1
            else:
                status = "Active"
            print(f"{number:<12} | {name[:22]:<22} | {acc_type:<8} | {balance:>12.2f} | {status:<7}")
            total += balance
        print("-" * width)
        print("Total accounts:", len(rows), "| Locked accounts:", locked_count)
        print("Bank me total paisa:", round(total, 2))
    print("=" * width)


# Admin ko kisi bhi account ki full statement dikhao
def admin_view_statement():
    number = input("Account number: ").strip()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM accounts WHERE account_number = ?", (number,))
    found = cursor.fetchone()
    conn.close()
    if found is None:
        print("Account nahi mila.")
        return
    show_statement(number, None)      # Step 6 ka wahi function dobara use kiya


# Interest rate badalna
def change_interest_rate():
    print("Abhi ka interest rate:", get_interest_rate(), "% saal")
    try:
        new_rate = float(input("Naya interest rate (0 se 20 ke beech): "))
    except ValueError:
        print("Rate number me dalo.")
        return
    if not math.isfinite(new_rate) or new_rate < 0 or new_rate > 20:
        print("Rate 0 se 20 ke beech hona chahiye.")
        return

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE settings SET value = ? WHERE name = 'interest_rate'", (new_rate,))
    conn.commit()
    conn.close()
    print("Interest rate update ho gaya:", new_rate, "% saal")


# Saare savings accounts ko is mahine ka interest do
def apply_interest_to_all():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT account_number FROM accounts WHERE account_type = 'savings'")
    numbers = cursor.fetchall()      # [(num1,), (num2,), ...]
    conn.close()

    if len(numbers) == 0:
        print("Koi savings account nahi hai.")
        return

    given = 0
    skipped = 0
    for row in numbers:
        number = row[0]
        ok, message = apply_interest(number)      # Step 7 ka function
        print(number, "->", message)
        if ok:
            given += 1
        else:
            skipped += 1
    print("Interest mila:", given, "accounts | Skip hue:", skipped, "accounts")


# Locked accounts ki list dikhao aur admin jise chahe unlock kare
def unlock_account():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT account_number, holder_name FROM accounts ORDER BY account_number")
    rows = cursor.fetchall()
    conn.close()

    # Sirf wo accounts chhaanto jo locked hain
    locked = []
    for row in rows:
        if is_locked(row[0]):
            locked.append(row)

    if len(locked) == 0:
        print("Koi account locked nahi hai.")
        return

    print("\nLocked accounts:")
    for row in locked:
        print("  ", row[0], "-", row[1])

    number = input("Unlock karne wala account number: ").strip()
    found = False
    for row in locked:
        if row[0] == number:
            found = True
    if not found:
        print("Ye account locked nahi hai ya mila nahi.")
        return

    set_failed_attempts(number, 0)      # ginti 0 = unlock
    print("Account", number, "unlock ho gaya. Ab wo normal login kar sakta hai.")


def admin_menu():
    while True:
        print("\n===== ADMIN MENU =====")
        print("1. View all accounts")
        print("2. View an account's statement")
        print("3. Change interest rate")
        print("4. Apply interest to all savings accounts")
        print("5. Unlock an account")
        print("6. Admin logout")
        choice = input("Enter choice (1-6): ").strip()

        if choice == "1":
            view_all_accounts()
        elif choice == "2":
            admin_view_statement()
        elif choice == "3":
            change_interest_rate()
        elif choice == "4":
            apply_interest_to_all()
        elif choice == "5":
            unlock_account()
        elif choice == "6":
            print("Admin logged out.")
            break
        else:
            print("Invalid choice! Try again.")


# ---------------- Main menu ----------------
ensure_settings()     # program shuru hote hi settings table tayyar rakho

while True:
    print("\n===== BANK MENU =====")
    print("1. Create account")
    print("2. Customer login")
    print("3. Admin login")
    print("4. Exit")
    choice = input("Enter choice (1-4): ").strip()

    if choice == "1":
        create_account()
    elif choice == "2":
        logged_in = login()
        if logged_in is not None:
            customer_menu(logged_in)
    elif choice == "3":
        if admin_login():
            admin_menu()
    elif choice == "4":
        print("Thank you!")
        break
    else:
        print("Invalid choice! Try again.")
