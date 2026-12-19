# ==============================================
# Step 1: Database setup (SQLite)
# Ye file sirf ek baar chalani hai - ye bank.db file
# aur uske andar 2 tables (accounts, transactions) banati hai.
# ==============================================

import sqlite3   # Python ka built-in module, kuch install nahi karna

# bank.db file se connection banao (agar file nahi hai to khud ban jaati hai)
conn = sqlite3.connect("bank.db")
cursor = conn.cursor()

# Table 1: accounts - har account ki ek row
cursor.execute("""
CREATE TABLE IF NOT EXISTS accounts (
    account_number TEXT PRIMARY KEY,   -- 8 digit number, har account ka alag
    holder_name    TEXT NOT NULL,      -- account holder ka naam
    account_type   TEXT NOT NULL,      -- 'savings' ya 'current'
    pin            TEXT NOT NULL,      -- login PIN
    balance        REAL NOT NULL       -- abhi ka balance
)
""")

# Table 2: transactions - har deposit/withdraw/transfer ki ek row
cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,  -- apne aap 1,2,3...
    account_number TEXT NOT NULL,      -- kis account ki transaction hai
    type           TEXT NOT NULL,      -- deposit / withdraw / transfer etc.
    amount         REAL NOT NULL,      -- kitne paise
    balance_after  REAL NOT NULL,      -- transaction ke baad balance
    date           TEXT NOT NULL       -- kab hui
)
""")

conn.commit()   # changes ko file me save karo
conn.close()    # connection band karo

print("Database ready! bank.db file ban gayi hai.")