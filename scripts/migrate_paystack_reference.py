import sqlite3

connection = sqlite3.connect("prophub.db")
cursor = connection.cursor()

cursor.execute("PRAGMA table_info(payments)")
columns = cursor.fetchall()

column_exists = False

for column in columns:
    if column[1] == "paystack_reference":
        column_exists = True

if not column_exists:
    cursor.execute(
        "ALTER TABLE payments ADD COLUMN paystack_reference TEXT"
    )
    print("Column added.")
else:
    print("Column already exists.")

cursor.execute("""
    CREATE UNIQUE INDEX IF NOT EXISTS
    uq_payments_paystack_reference
    ON payments (paystack_reference)
""")

connection.commit()
connection.close()

print("Database updated.")
