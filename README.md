# Python Bank — Terminal Banking System

A menu-driven banking application built with **Python** and **SQLite**. Customers can open accounts, deposit, withdraw, transfer money, and view statements. An admin can manage interest rates and unlock accounts. All data is stored in a database, so it survives restarts.

> Built step by step as a learning project. A web version (Flask) is planned next.

## Features

**Customer**
- Create a **savings** or **current** account with a 4-digit PIN (PIN is stored as a hash, never as plain text)
- Login with account number + PIN
- Check balance, **deposit**, **withdraw** (overdraft protection), **transfer** to another account
- **Mini statement** (last 5) and **full statement** with separate Debit / Credit columns
- Collect **monthly interest** on savings accounts (once per month)

**Security**
- Account **locks after 3 wrong PINs**; the attempt count is saved in the database, so restarting the program does not reset it
- Only the admin can unlock a locked account
- Input validation everywhere (empty names, wrong PIN format, negative / `nan` / `inf` amounts, unknown accounts)

**Admin**
- Admin password is set on first use (no default password in the code)
- View all accounts with status (Active / LOCKED) and total money in the bank
- View any account's statement
- Change the interest rate
- Apply monthly interest to all savings accounts
- Unlock locked accounts

## Tech stack

- Python 3.8+
- SQLite (built-in `sqlite3` module)
- Only standard library: `sqlite3`, `hashlib`, `random`, `math`, `datetime`

No `pip install` needed.

## How to run

```bash
python bank.py
```

The database file `bank.db` is created automatically on the first run.

To use admin features, choose **3. Admin login** — the first time, you will be asked to set an admin password.

## Sample statement

```
==================================================================================
                                ACCOUNT STATEMENT
==================================================================================
Holder  : Ravi Sharma
Account : 58630969 (savings)
Balance : 4013.33
==================================================================================
Date & Time      | Description            |      Debit |     Credit |      Balance
----------------------------------------------------------------------------------
2026-12-19 18:07 | Opening balance        |            |    5000.00 |      5000.00
2026-12-19 18:07 | Deposit                |            |    1000.00 |      6000.00
2026-12-19 18:07 | Withdraw               |     500.00 |            |      5500.00
2026-12-19 18:07 | Transfer to 13102104   |    1500.00 |            |      4000.00
2026-12-19 18:07 | Interest               |            |      13.33 |      4013.33
----------------------------------------------------------------------------------
TOTAL                                          2000.00      6013.33
==================================================================================
```

## Database design

| Table | Purpose |
|---|---|
| `accounts` | account number, holder name, type, hashed PIN, balance |
| `transactions` | every opening / deposit / withdraw / transfer / interest entry with balance after it |
| `settings` | interest rate |
| `admin` | hashed admin password |
| `login_attempts` | wrong-PIN count per account (3 = locked) |

## Concepts demonstrated

- **Atomic transactions**: a transfer updates both balances and writes both history entries in one `commit()`, so either everything happens or nothing does
- **Parameterized SQL queries** (`?` placeholders) to prevent SQL injection
- **Hashing** of PINs and the admin password with SHA-256
- **Code reuse**: the admin panel reuses the customer functions (`show_statement`, `apply_interest`)
- **Persistent state**: lock counter and settings live in the database, not in variables
- Input validation and clear error messages

## Project structure

```
banking-system/
├── bank.py        # the whole application
├── README.md
└── .gitignore     # keeps bank.db (user data) out of Git
```

## Limitations and future improvements

- Use a salted hash (e.g. bcrypt) instead of plain SHA-256
- Hide password input with `getpass`
- Store money as integers (paise) or `Decimal` instead of `float`
- Time-based lock (auto-unlock after some minutes) and a lock for admin login
- Split the code into modules (`database.py`, `customer.py`, `admin.py`)
- **Flask website version** using the same database

## Author

Ayush kumar — B.Tech CSE (AI)
